#!/usr/bin/env python3
"""
Replay Trader - 本地服务器
功能：
  1. 托管同目录下的 index.html（访问 http://localhost:8000）
  2. 本地行情代理（走你本机 IP，零跨域），支持三个源：
       /api/yahoo    Yahoo 美股/ETF（日内自动改用 period 窗口；失败回退 Stooq 日线）
       /api/sina     新浪财经 A股/ETF（国内最稳，5 分钟原生支持）
       /api/binance  币安加密货币（全球最稳，无需密钥）
     所有源统一归一为 Yahoo 同构 JSON，前端无需为不同源写解析。

用法：
  python server.py            # 默认 8000 端口
  python server.py 9000       # 指定端口
然后浏览器打开 http://localhost:8000
"""
import http.server
import urllib.request
import urllib.parse
import urllib.error
import json
import os
import sys
import csv
import io
import time
import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIR = os.path.dirname(os.path.abspath(__file__))
CTYPES = {
    '.html': 'text/html; charset=utf-8',
    '.js': 'application/javascript',
    '.css': 'text/css',
    '.json': 'application/json',
    '.csv': 'text/csv',
}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', 'Accept': 'application/json'}

# 日内周期 -> Yahoo 取数窗口（天）。免费接口 1m 仅约 7 天、5m 约 40~60 天。
INTRADAY_WINDOW = {'1m': 7, '5m': 40, '15m': 60, '1h': 365}


def fetch_url(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def yahoo_shape(ts, o, h, l, c, v, name):
    return {
        "chart": {"result": [{
            "meta": {"shortName": name},
            "timestamp": ts,
            "indicators": {"quote": [{"open": o, "high": h, "low": l, "close": c, "volume": v}]}
        }], "error": None}
    }


def yahoo_shape_from_stooq(symbol):
    """Stooq 日线 CSV -> Yahoo 同构（兜底用，仅日线）"""
    url = f"https://stooq.com/q/d/l/?s={urllib.parse.quote(symbol.lower())}.us&i=d"
    try:
        raw = fetch_url(url).decode('utf-8', errors='ignore')
    except Exception:
        return None
    reader = csv.DictReader(io.StringIO(raw))
    ts, o, h, l, c, v = [], [], [], [], [], []
    for row in reader:
        try:
            d = datetime.datetime.strptime(row['Date'], '%Y-%m-%d')
            ts.append(int(d.timestamp()))
            o.append(float(row['Open'])); h.append(float(row['High']))
            l.append(float(row['Low'])); c.append(float(row['Close']))
            v.append(float(row.get('Volume', 0) or 0))
        except Exception:
            continue
    if not ts:
        return None
    return yahoo_shape(ts, o, h, l, c, v, symbol.upper())


def sina_shape(symbol, interval):
    scale = {'1m': '1', '5m': '5', '15m': '15', '1h': '60', '1d': '240', '1wk': '240', '1mo': '240'}.get(interval, '240')
    url = (f"https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
           f"CN_MarketData.getKLineData?symbol={symbol}&scale={scale}&ma=no&datalen=700")
    raw = fetch_url(url).decode('utf-8', errors='ignore').strip()
    # 个别情况下返回带 BOM 或前缀，做容错
    if raw.startswith('﻿'):
        raw = raw.lstrip('﻿')
    if not raw:
        raise ValueError('新浪返回为空（可能被限流）')
    arr = json.loads(raw)
    if not isinstance(arr, list) or not arr:
        raise ValueError('新浪返回非K线数据（可能代码无效或被限流）')
    ts, o, h, l, c, v = [], [], [], [], [], []
    for r in arr:
        dt = datetime.datetime.strptime(r['day'], '%Y-%m-%d %H:%M:%S').replace(
            tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
        t = int(dt.timestamp())
        ts.append(t); o.append(float(r['open'])); h.append(float(r['high']))
        l.append(float(r['low'])); c.append(float(r['close'])); v.append(float(r.get('volume', 0) or 0))
    return yahoo_shape(ts, o, h, l, c, v, symbol.upper())


def binance_shape(symbol, interval):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol.upper()}&interval={interval}&limit=1000"
    arr = json.loads(fetch_url(url).decode('utf-8'))
    if not isinstance(arr, list) or not arr:
        raise ValueError('币安返回空数据（可能需要梯子/网络不可达）')
    ts, o, h, l, c, v = [], [], [], [], [], []
    for k in arr:
        ts.append(int(k[0] / 1000)); o.append(float(k[1])); h.append(float(k[2]))
        l.append(float(k[3])); c.append(float(k[4])); v.append(float(k[5]))
    return yahoo_shape(ts, o, h, l, c, v, symbol.upper())


def yahoo_url(symbol, rng, interval):
    if interval in INTRADAY_WINDOW:
        now = int(time.time())
        p1 = now - INTRADAY_WINDOW[interval] * 86400
        return (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
                f"?period1={p1}&period2={now}&interval={interval}")
    return (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
            f"?range={rng}&interval={interval}")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype='application/json'):
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        symbol = qs.get('symbol', ['AAPL'])[0]
        rng = qs.get('range', ['1y'])[0]
        interval = qs.get('interval', ['1d'])[0]

        # ---- Yahoo ----
        if parsed.path == '/api/yahoo':
            yahoo_ok = False
            for host in ('query1', 'query2'):
                try:
                    data = fetch_url(yahoo_url(symbol, rng, interval))
                    json.loads(data)
                    self._send(200, data, 'application/json')
                    yahoo_ok = True
                    break
                except Exception:
                    continue
            if yahoo_ok:
                return
            # 日内周期（1m/5m/15m/1h）回退到 Stooq 日线会误导回放，直接报错让用户换源/换 IP。
            # 仅日线周期才用 Stooq 兜底。
            if interval not in INTRADAY_WINDOW:
                stooq = yahoo_shape_from_stooq(symbol)
                if stooq:
                    self._send(200, json.dumps(stooq).encode('utf-8'), 'application/json')
                    return
            self._send(502, json.dumps({'error': 'Yahoo 美股行情不可用（多为 IP 被限流 429）。'
                + ('日内周期已禁用日线兜底，请换住宅 IP、或用币安/CSV 源。' if interval in INTRADAY_WINDOW else '可能代码无效或被限流。')}))
            return

        # ---- 新浪 A股/ETF ----
        if parsed.path == '/api/sina':
            try:
                self._send(200, json.dumps(sina_shape(symbol, interval)).encode('utf-8'), 'application/json')
                return
            except Exception as e:
                self._send(502, json.dumps({'error': f'新浪行情失败: {e}'}))
                return

        # ---- 币安加密 ----
        if parsed.path == '/api/binance':
            try:
                self._send(200, json.dumps(binance_shape(symbol, interval)).encode('utf-8'), 'application/json')
                return
            except Exception as e:
                self._send(502, json.dumps({'error': f'币安行情失败: {e}'}))
                return

        # ---- 静态文件 ----
        path = parsed.path
        if path in ('/', ''):
            path = '/index.html'
        fp = os.path.normpath(os.path.join(DIR, path.lstrip('/')))
        if not fp.startswith(DIR):
            self._send(403, 'forbidden')
            return
        if os.path.isfile(fp):
            ext = os.path.splitext(fp)[1].lower()
            with open(fp, 'rb') as f:
                self._send(200, f.read(), CTYPES.get(ext, 'application/octet-stream'))
        else:
            self._send(404, 'not found')

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    srv = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print(f"Replay Trader 已启动 -> http://localhost:{port}")
    print("按 Ctrl+C 停止")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
