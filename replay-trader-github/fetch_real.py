#!/usr/bin/env python3
"""
fetch_real.py - 抓取真实美股 K 线并保存为 CSV（用于 replay-trader 上传回放）

重要：本脚本必须在「你自己的机器」上运行（家庭宽带 / 住宅 IP / 有国际网络）。
      若在有国际网络的云服务器或公司网出口运行，Yahoo 可能返回 429 限流，
      此时可加 --key 你的 Twelve Data 免费 key 作为兜底。

用法：
  python fetch_real.py                            # 默认抓取 NVDA 近 15 天 5m
  python fetch_real.py --symbol AAPL --days 30 --interval 5m
  python fetch_real.py --key 你的TWELVE_KEY       # Yahoo 失败时自动用 Twelve Data
  python fetch_real.py --out my_nvda.csv          # 指定输出文件名
"""
import argparse
import csv
import datetime
import json
import sys
import time
import urllib.parse
import urllib.request

# Yahoo 日内周期可取的最大历史窗口（天），免费接口限制
YAHOO_INTRADAY_WINDOW = {'5m': 40, '15m': 60, '1h': 365}


def fetch_yahoo(symbol, days, interval):
    now = int(time.time())
    if interval in YAHOO_INTRADAY_WINDOW:
        win = min(days, YAHOO_INTRADAY_WINDOW[interval])
        p1 = now - win * 86400
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
               f"{urllib.parse.quote(symbol)}?period1={p1}&period2={now}&interval={interval}")
    else:
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
               f"{urllib.parse.quote(symbol)}?range={days}d&interval={interval}")
    last_err = None
    for host in ('query1', 'query2'):
        try:
            u = url.replace('query1', host)
            req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=25) as r:
                j = json.loads(r.read())
            res = j['chart']['result'][0]
            ts = res['timestamp']
            q = res['indicators']['quote'][0]
            bars = [(ts[i], q['open'][i], q['high'][i], q['low'][i], q['close'][i], q['volume'][i])
                    for i in range(len(ts))]
            if not bars:
                raise RuntimeError('返回为空')
            return bars
        except Exception as e:
            last_err = e
    raise RuntimeError(f'Yahoo 失败: {last_err}')


def fetch_twelve(symbol, days, interval, key):
    # Twelve Data 免费额度 800 条/天，5m 约 78 根/交易日，足够 15 天
    out_size = days * 80
    url = (f"https://api.twelvedata.com/time_series?symbol={urllib.parse.quote(symbol)}"
           f"&interval={interval}&outputsize={out_size}&apikey={key}")
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    j = json.loads(urllib.request.urlopen(req, timeout=25).read())
    if 'values' not in j:
        raise RuntimeError(j.get('message', 'Twelve Data 返回异常'))
    bars = []
    for v in j['values'][::-1]:  # API 默认倒序，反转成时间升序
        t = int(datetime.datetime.strptime(v['datetime'], '%Y-%m-%d %H:%M:%S').timestamp())
        bars.append((t, float(v['open']), float(v['high']), float(v['low']),
                    float(v['close']), float(v['volume'])))
    if not bars:
        raise RuntimeError('返回为空')
    return bars


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--symbol', default='NVDA')
    ap.add_argument('--days', type=int, default=15)
    ap.add_argument('--interval', default='5m')
    ap.add_argument('--out', default=None)
    ap.add_argument('--key', default='', help='Twelve Data API key（Yahoo 失败兜底）')
    a = ap.parse_args()

    out = a.out or f"{a.symbol.lower()}_{a.interval}_{a.days}d_REAL.csv"
    bars = None
    src = ''
    try:
        bars = fetch_yahoo(a.symbol, a.days, a.interval)
        src = 'Yahoo'
    except Exception as e:
        print(f'[WARN] Yahoo 失败: {e}')
        if a.key:
            try:
                bars = fetch_twelve(a.symbol, a.days, a.interval, a.key)
                src = 'Twelve Data'
            except Exception as e2:
                print(f'[WARN] Twelve Data 也失败: {e2}')

    if not bars:
        print('❌ 两个真实源都失败。常见原因：数据中心 IP 被 Yahoo 限流(429)。')
        print('   解决：')
        print('   ① 在本机用家庭宽带/住宅 IP 运行本脚本；')
        print('   ② 加 --key 你的 Twelve Data 免费 key（https://twelvedata.com 注册）；')
        print('   ③ 直接用 replay-trader 的 server.py + 软件内 Yahoo 源（走你本机 IP，零跨域）。')
        sys.exit(1)

    bars.sort(key=lambda x: x[0])
    with open(out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Date', 'Open', 'High', 'Low', 'Close', 'Volume'])
        for t, o, h, l, c, v in bars:
            w.writerow([datetime.datetime.utcfromtimestamp(t).strftime('%Y-%m-%d %H:%M:%S'),
                        o, h, l, c, v])
    print(f'✅ 真实数据已保存: {out}')
    print(f'   来源: {src} | 根数: {len(bars)} | 首根时间: {bars[0][0]} | 末根时间: {bars[-1][0]}')


if __name__ == '__main__':
    main()
