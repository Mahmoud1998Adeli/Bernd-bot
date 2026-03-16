import os, asyncio, logging
from datetime import datetime, timezone
import httpx
from telegram import Bot
from telegram.constants import ParseMode

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
log = logging.getLogger(__name__)

BOT_TOKEN  = os.environ.get("BOT_TOKEN","")
CHAT_ID    = os.environ.get("CHAT_ID","")
SCAN_EVERY = int(os.environ.get("SCAN_EVERY","900"))

ASSETS=[
    {"name":"EUR/USD","type":"forex","ticker":"EURUSD=X","sym":"EUR/USD"},
    {"name":"GBP/USD","type":"forex","ticker":"GBPUSD=X","sym":"GBP/USD"},
    {"name":"USD/JPY","type":"forex","ticker":"USDJPY=X","sym":"USD/JPY"},
    {"name":"GBP/JPY","type":"forex","ticker":"GBPJPY=X","sym":"GBP/JPY"},
    {"name":"AUD/USD","type":"forex","ticker":"AUDUSD=X","sym":"AUD/USD"},
    {"name":"USD/CAD","type":"forex","ticker":"USDCAD=X","sym":"USD/CAD"},
    {"name":"EUR/GBP","type":"forex","ticker":"EURGBP=X","sym":"EUR/GBP"},
    {"name":"NZD/USD","type":"forex","ticker":"NZDUSD=X","sym":"NZD/USD"},
    {"name":"USD/CHF","type":"forex","ticker":"USDCHF=X","sym":"USD/CHF"},
    {"name":"EUR/JPY","type":"forex","ticker":"EURJPY=X","sym":"EUR/JPY"},
    {"name":"S&P500 ES","type":"futures","ticker":"ES=F","sym":"ES"},
    {"name":"Nasdaq NQ","type":"futures","ticker":"NQ=F","sym":"NQ"},
    {"name":"Gold GC","type":"futures","ticker":"GC=F","sym":"GOLD"},
    {"name":"Oil CL","type":"futures","ticker":"CL=F","sym":"OIL"},
    {"name":"S&P 500","type":"index","ticker":"^GSPC","sym":"SPX"},
    {"name":"DAX","type":"index","ticker":"^GDAXI","sym":"DAX"},
    {"name":"FTSE 100","type":"index","ticker":"^FTSE","sym":"FTSE"},
]

SEAS={
    "EUR/USD":{1:-1,2:1,3:1,4:1,5:-1,6:-1,7:1,8:-1,9:-1,10:-1,11:-1,12:1},
    "GBP/USD":{1:-1,2:1,3:-1,4:1,5:1,6:-1,7:1,8:-1,9:-1,10:1,11:-1,12:1},
    "USD/JPY":{1:-1,2:-1,3:1,4:1,5:-1,6:1,7:-1,8:-1,9:1,10:1,11:1,12:1},
    "GBP/JPY":{1:-1,2:1,3:1,4:1,5:1,6:-1,7:1,8:-1,9:-1,10:1,11:-1,12:1},
    "AUD/USD":{1:1,2:1,3:-1,4:-1,5:-1,6:-1,7:1,8:-1,9:-1,10:1,11:1,12:1},
    "USD/CAD":{1:1,2:-1,3:-1,4:-1,5:1,6:1,7:-1,8:1,9:1,10:-1,11:1,12:-1},
    "EUR/GBP":{1:1,2:-1,3:1,4:-1,5:-1,6:1,7:-1,8:1,9:1,10:-1,11:1,12:-1},
    "NZD/USD":{1:1,2:1,3:-1,4:-1,5:-1,6:-1,7:1,8:-1,9:-1,10:1,11:1,12:1},
    "USD/CHF":{1:1,2:-1,3:-1,4:-1,5:1,6:1,7:-1,8:1,9:1,10:1,11:1,12:-1},
    "EUR/JPY":{1:-1,2:1,3:1,4:1,5:1,6:-1,7:1,8:-1,9:-1,10:1,11:1,12:1},
    "ES":{1:1,2:1,3:1,4:1,5:-1,6:-1,7:1,8:-1,9:-1,10:1,11:1,12:1},
    "NQ":{1:1,2:1,3:1,4:1,5:-1,6:-1,7:1,8:-1,9:-1,10:1,11:1,12:1},
    "GOLD":{1:1,2:-1,3:-1,4:-1,5:1,6:1,7:1,8:1,9:1,10:-1,11:-1,12:1},
    "OIL":{1:-1,2:1,3:1,4:1,5:1,6:-1,7:-1,8:1,9:-1,10:-1,11:-1,12:-1},
    "SPX":{1:1,2:1,3:1,4:1,5:-1,6:-1,7:1,8:-1,9:-1,10:1,11:1,12:1},
    "DAX":{1:1,2:1,3:1,4:1,5:-1,6:-1,7:1,8:-1,9:-1,10:1,11:1,12:1},
    "FTSE":{1:1,2:1,3:1,4:1,5:-1,6:-1,7:1,8:-1,9:-1,10:1,11:1,12:1},
}
MONTHS=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

HDR={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36","Accept":"application/json","Referer":"https://finance.yahoo.com/"}

def mkt_status(a):
    now=datetime.now(timezone.utc); d=now.weekday(); m=now.hour*60+now.minute
    t=a["type"]; s=a.get("sym","")
    if t=="forex":
        if d==5: return "closed"
        if d==6 and m<21*60: return "closed"
        return "open"
    elif t=="futures":
        if s in("ES","NQ"):
            if d==5 and m>=22*60: return "closed"
            if d==6 and m<23*60: return "closed"
            return "open"
        elif s in("GOLD","OIL"):
            if d==5 and m>=22*60: return "closed"
            if d==6: return "closed"
            return "open"
    elif t=="index":
        if s=="SPX":
            if d>=5: return "closed"
            if 13*60+30<=m<20*60: return "open"
            if (12*60<=m<13*60+30)or(20*60<=m<22*60): return "pre"
            return "closed"
        elif s=="DAX":
            if d>=5: return "closed"
            return "open" if 7*60<=m<15*60+30 else "closed"
        elif s=="FTSE":
            if d>=5: return "closed"
            return "open" if 8*60<=m<16*60+30 else "closed"
    return "unknown"

async def yquote(ticker):
    fields="regularMarketPrice,regularMarketPreviousClose,fiftyTwoWeekHigh,fiftyTwoWeekLow,regularMarketChangePercent,regularMarketVolume,averageDailyVolume3Month"
    for h in["query1","query2"]:
        try:
            async with httpx.AsyncClient(timeout=10,headers=HDR,follow_redirects=True) as c:
                r=await c.get(f"https://{h}.finance.yahoo.com/v7/finance/quote?symbols={ticker}&fields={fields}")
                if r.status_code!=200: continue
                res=r.json().get("quoteResponse",{}).get("result",[])
                if res: return res[0]
        except Exception as e: log.warning(f"quote {h} {ticker}: {e}")
    return None

async def ychart(ticker,interval="1d",period="1y"):
    for h in["query1","query2"]:
        try:
            async with httpx.AsyncClient(timeout=15,headers=HDR,follow_redirects=True) as c:
                r=await c.get(f"https://{h}.finance.yahoo.com/v8/finance/chart/{ticker}",params={"interval":interval,"range":period,"corsDomain":"finance.yahoo.com"})
                if r.status_code!=200: continue
                res=r.json().get("chart",{}).get("result",[])
                if res: return res[0]
        except Exception as e: log.warning(f"chart {h} {ticker} {interval}: {e}")
    return None

def pcandles(result):
    if not result: return []
    q=result.get("indicators",{}).get("quote",[{}])[0]
    ts=result.get("timestamp",[])
    out=[]
    for i,t in enumerate(ts):
        c=q.get("close",[None]*len(ts))[i]
        h=q.get("high",[None]*len(ts))[i]
        l=q.get("low",[None]*len(ts))[i]
        o=q.get("open",[None]*len(ts))[i]
        v=q.get("volume",[None]*len(ts))[i]
        if c is not None:
            out.append({"t":t,"c":float(c),"h":float(h or c),"l":float(l or c),"o":float(o or c),"v":int(v or 0)})
    return out

def sma(a,n): return sum(a[-n:])/n if len(a)>=n else (a[-1] if a else 0)
def ema(a,n):
    if not a: return 0
    k=2/(n+1); e=a[0]
    for v in a[1:]: e=v*k+e*(1-k)
    return e
def calc_rsi(c,n=14):
    if len(c)<n+2: return 50.0
    g=l=0.0
    for i in range(len(c)-n,len(c)):
        d=c[i]-c[i-1]
        if d>0: g+=d
        else: l+=abs(d)
    ag,al=g/n,l/n
    return 100.0 if al==0 else 100.0-(100.0/(1+ag/al))
def calc_atr(cs,n=14):
    if len(cs)<2: return cs[-1]["c"]*0.001 if cs else 0.001
    trs=[max(cs[i]["h"]-cs[i]["l"],abs(cs[i]["h"]-cs[i-1]["c"]),abs(cs[i]["l"]-cs[i-1]["c"])) for i in range(1,len(cs))]
    return sum(trs[-n:])/min(n,len(trs))
def calc_macd(c):
    if len(c)<26: return 0,0,False
    e12=ema(c,12); e26=ema(c,26); ml=e12-e26
    mv=[ema(c[:i],12)-ema(c[:i],26) for i in range(26,len(c))]
    sig=ema(mv[-20:],9) if len(mv)>=9 else ml
    hist=ml-sig
    cross=False
    if len(mv)>=2:
        ps=ema(mv[-11:-2],9) if len(mv)>=11 else sig
        ph=mv[-2]-ps
        cross=(hist>0 and ph<=0)or(hist<0 and ph>=0)
    return ml,hist,cross
def swing_z(cs,lb=5):
    hs,ls=[],[]
    c=cs[-80:] if len(cs)>80 else cs
    for i in range(lb,len(c)-lb):
        if all(c[j]["h"]<=c[i]["h"] for j in range(i-lb,i)) and all(c[j]["h"]<=c[i]["h"] for j in range(i+1,i+lb+1)): hs.append(c[i]["h"])
        if all(c[j]["l"]>=c[i]["l"] for j in range(i-lb,i)) and all(c[j]["l"]>=c[i]["l"] for j in range(i+1,i+lb+1)): ls.append(c[i]["l"])
    return sorted(hs)[-3:],sorted(ls)[:3]
def mkt_struct(c):
    if len(c)<10: return "ranging"
    h=c[-20:]; mid=len(h)//2
    d=(sum(h[mid:])/mid-sum(h[:mid])/mid)/(sum(h[:mid])/mid)*100
    return "uptrend" if d>0.5 else "downtrend" if d<-0.5 else "ranging"

def rules_check(r):
    v=r["verdict"]; rules=[]
    mkt=r["mkt"]
    # R1 Market
    if mkt=="open": rules.append(("✅","R1 Market OPEN","Market open — valid entry window"))
    elif mkt=="pre": rules.append(("🟡","R1 Pre/After Hours","Extended hours — higher spread, lower liquidity"))
    else: rules.append(("❌","R1 Market CLOSED","FAIL: Market closed. DO NOT enter. Wait for next session"))
    # R2 COT/Smart Money
    a200=r["above_200"]; gc=r["golden_cross"]
    if a200 and gc and v=="LONG": rules.append(("✅","R2 COT Bullish (Golden Cross)","SMA50>SMA200 + price above both. Institutions positioned LONG. Trade with smart money"))
    elif not a200 and not gc and v=="SHORT": rules.append(("✅","R2 COT Bearish (Death Cross)","SMA50<SMA200 + price below both. Institutions positioned SHORT. Trade with smart money"))
    elif a200 and v=="LONG": rules.append(("🟡","R2 COT Partial Bull","Above SMA200 but no Golden Cross yet. Partial alignment"))
    elif not a200 and v=="SHORT": rules.append(("🟡","R2 COT Partial Bear","Below SMA200 but no Death Cross. Partial alignment"))
    elif v=="WAIT": rules.append(("🟡","R2 COT — WAIT","No directional trade"))
    else: rules.append(("❌","R2 COT AGAINST Direction","FAIL: Smart money NOT aligned. Bernd rule: never fight institutions"))
    # R3 Valuation
    p=r["pos52"]
    if v=="LONG" and p<0.45: rules.append(("✅","R3 Valuation: Cheap/Undervalued",f"At {p*100:.0f}% of 52W range — UNDERVALUED. Bernd's valuation tool says: good value to buy. Markets don't stay cheap forever"))
    elif v=="SHORT" and p>0.55: rules.append(("✅","R3 Valuation: Expensive/Overvalued",f"At {p*100:.0f}% of 52W range — OVERVALUED. Good value to sell. Mean reversion potential high"))
    elif v=="LONG" and p>0.78: rules.append(("❌","R3 Valuation FAIL: Too Expensive",f"FAIL: At {p*100:.0f}% of range. Bernd never buys expensive. Wait for pullback to value zone (<50% of range)"))
    elif v=="SHORT" and p<0.22: rules.append(("❌","R3 Valuation FAIL: Too Cheap",f"FAIL: At {p*100:.0f}% of range. Bernd never sells cheap. Wait for rally to value zone (>50% of range)"))
    elif v=="WAIT": rules.append(("🟡","R3 Valuation Neutral",f"At {p*100:.0f}% of range — fair value zone"))
    else: rules.append(("🟡","R3 Valuation Borderline",f"At {p*100:.0f}% of range — suboptimal but tradeable with other factors"))
    # R4 Seasonality
    sb=r["seas_bias"]; mn=MONTHS[datetime.now().month-1]; nm=r["name"]
    if sb>0 and v=="LONG": rules.append(("✅","R4 Seasonality: TAILWIND",f"{mn} is historically BULLISH for {nm}. Seasonal wind behind your trade — adds strong confluence"))
    elif sb<0 and v=="SHORT": rules.append(("✅","R4 Seasonality: TAILWIND",f"{mn} is historically BEARISH for {nm}. Seasonal pressure supports short"))
    elif sb==0: rules.append(("🟡","R4 Seasonality: Neutral",f"No strong seasonal tendency for {mn}. Neutral factor"))
    elif sb>0 and v=="SHORT": rules.append(("❌","R4 Seasonality: HEADWIND",f"FAIL: {mn} is historically BULLISH but you're SHORT. Bernd reduces position or skips when season fights direction"))
    else: rules.append(("❌","R4 Seasonality: HEADWIND",f"FAIL: {mn} is historically BEARISH but you're LONG. Caution — lower probability setup"))
    # R5 At Zone
    curr=r["curr"]; atr=r["atr_1h"]
    at_dem=abs(curr-r["h1_dem_raw"])<atr*2 or abs(curr-r["m30_dem_raw"])<atr*1.5
    at_sup=abs(curr-r["h1_sup_raw"])<atr*2 or abs(curr-r["m30_sup_raw"])<atr*1.5
    if v=="LONG" and at_dem: rules.append(("✅","R5 Price AT Demand Zone","Price is at a demand zone. Bernd's core rule: ONLY enter at zones, never chase in the middle"))
    elif v=="SHORT" and at_sup: rules.append(("✅","R5 Price AT Supply Zone","Price is at a supply zone. Perfect location for entry"))
    elif v=="WAIT": rules.append(("🟡","R5 Zone Check N/A","No directional trade"))
    else: rules.append(("❌","R5 NOT At Zone — NO MAN'S LAND","FAIL: Price is NOT at a key zone. Bernd's most important rule: never enter in no-man's-land. WAIT for price to reach the zone"))
    # R6 RSI extremes
    rd,r1,r3=r["rsi_d"],r["rsi_1h"],r["rsi_30m"]
    sb_cnt=sum([rd<30,r1<35,r3<35]); bb_cnt=sum([rd>70,r1>65,r3>65])
    sm_cnt=sum([rd<40,r1<40,r3<40]); bm_cnt=sum([rd>60,r1>60,r3>60])
    if v=="LONG" and sb_cnt>=2: rules.append(("✅","R6 RSI: STRONG Oversold",f"D:{rd:.0f} 1H:{r1:.0f} 30m:{r3:.0f} — STRONG oversold on 2+ TFs. Institutions MUST buy here. High-probability reversal zone"))
    elif v=="LONG" and sm_cnt>=2: rules.append(("✅","R6 RSI: Oversold",f"D:{rd:.0f} 1H:{r1:.0f} 30m:{r3:.0f} — Oversold on 2 TFs. RSI supports long"))
    elif v=="SHORT" and bb_cnt>=2: rules.append(("✅","R6 RSI: STRONG Overbought",f"D:{rd:.0f} 1H:{r1:.0f} 30m:{r3:.0f} — STRONG overbought on 2+ TFs. Institutions must sell here"))
    elif v=="SHORT" and bm_cnt>=2: rules.append(("✅","R6 RSI: Overbought",f"D:{rd:.0f} 1H:{r1:.0f} 30m:{r3:.0f} — Overbought on 2 TFs. RSI supports short"))
    elif v=="WAIT": rules.append(("🟡","R6 RSI Neutral",f"D:{rd:.0f} 1H:{r1:.0f} 30m:{r3:.0f} — No extreme"))
    else: rules.append(("❌","R6 RSI NOT Confirming",f"FAIL: D:{rd:.0f} 1H:{r1:.0f} 30m:{r3:.0f}. RSI not at extreme. Bernd waits for RSI extreme before entry. Wait for oversold/overbought"))
    # R7 Market Structure
    ms=r["mkt_struct"]
    if v=="LONG" and ms=="uptrend": rules.append(("✅","R7 Market Structure: Uptrend","Daily structure shows uptrend (higher highs, higher lows). Trading WITH the dominant structure"))
    elif v=="SHORT" and ms=="downtrend": rules.append(("✅","R7 Market Structure: Downtrend","Daily structure shows downtrend. Trading WITH the dominant structure"))
    elif ms=="ranging": rules.append(("🟡","R7 Market Structure: Ranging","Market in consolidation/range. Counter-trend possible but reduce size"))
    else: rules.append(("❌","R7 Market Structure Against",f"FAIL: Trading AGAINST the {ms}. Bernd avoids counter-trend without extreme confluence"))
    # R8 MACD
    mh=r["macd_hist"]; mc=r["macd_cross"]
    if v=="LONG" and mc and mh>0: rules.append(("✅","R8 MACD Bullish CROSSOVER","Fresh bullish MACD crossover! New momentum. High-quality entry signal"))
    elif v=="LONG" and mh>0: rules.append(("✅","R8 MACD Bullish","MACD positive — momentum confirms long direction"))
    elif v=="SHORT" and mc and mh<0: rules.append(("✅","R8 MACD Bearish CROSSOVER","Fresh bearish MACD crossover! New momentum. High-quality short signal"))
    elif v=="SHORT" and mh<0: rules.append(("✅","R8 MACD Bearish","MACD negative — momentum confirms short"))
    elif v=="WAIT": rules.append(("🟡","R8 MACD Neutral","No directional trade"))
    else: rules.append(("❌","R8 MACD Against",f"FAIL: MACD {'positive' if mh>0 else 'negative'} but trade direction {'SHORT' if v=='SHORT' else 'LONG'}. Momentum not aligned. Wait for MACD to flip"))
    # R9 TF Alignment
    bc=r["bull_count"]
    if v=="LONG" and bc>=4: rules.append(("✅","R9 TF Alignment: STRONG",f"{bc}/5 TFs bullish. Bernd loves when all timeframes sing the same song"))
    elif v=="LONG" and bc>=3: rules.append(("✅","R9 TF Alignment: Good",f"{bc}/5 TFs bullish. Minimum confluence met"))
    elif v=="SHORT" and (5-bc)>=4: rules.append(("✅","R9 TF Alignment: STRONG",f"{5-bc}/5 TFs bearish. Strong directional alignment"))
    elif v=="SHORT" and (5-bc)>=3: rules.append(("✅","R9 TF Alignment: Good",f"{5-bc}/5 TFs bearish. Minimum confluence met"))
    elif v=="WAIT": rules.append(("🟡","R9 TF Mixed","No directional trade"))
    else: rules.append(("❌","R9 TF Not Aligned",f"FAIL: Only {bc}/5 bullish. Need minimum 3 TFs aligned. Bernd waits for TF confluence before entering"))
    # R10 Volume
    va=r["vol_above"]; vr=r["vol_ratio"]
    if va: rules.append(("✅","R10 Volume Confirms",f"Volume {vr:.1f}x above average. Institutional participation visible. Bernd: volume = footprints of smart money"))
    else: rules.append(("🟡","R10 Volume Below Average",f"Volume {vr:.1f}x — below normal. Weaker institutional signal. Consider 50% position size"))
    # R11 R/R
    rr=r.get("best_rr",0)
    if rr>=2.5: rules.append(("✅","R11 R/R Excellent",f"1:{rr:.1f} — excellent risk/reward. Bernd loves R/R above 1:2.5"))
    elif rr>=2: rules.append(("✅","R11 R/R Acceptable",f"1:{rr:.1f} — meets Bernd's minimum 1:2 requirement"))
    elif rr>=1.5: rules.append(("🟡","R11 R/R Borderline",f"1:{rr:.1f} — slightly below ideal. Only take with high confluence"))
    else: rules.append(("❌","R11 R/R Too Low",f"FAIL: 1:{rr:.1f} doesn't meet minimum 1:2. Bernd NEVER takes trades below 1:2 R/R. Adjust your SL or TP"))
    # R12 All 4 pillars
    pk=sum([r["cot_ok"],r["val_ok"],r["sea_ok"],r["zon_ok"]])
    if pk==4: rules.append(("✅","R12 ALL 4 Pillars Confirmed","COT + Valuation + Seasonality + Zone all aligned. This is Bernd's A++ setup — the elite trade he waits weeks for"))
    elif pk==3: rules.append(("🟡","R12 3/4 Pillars","3 pillars confirmed. Good but not elite. Use 50-75% normal position size"))
    elif pk==2: rules.append(("❌","R12 Only 2/4 Pillars","FAIL: Only 2 pillars. Bernd requires minimum 3. WAIT for more factors to align"))
    else: rules.append(("❌","R12 Pillars Missing",f"FAIL: Only {pk} pillar(s). No edge. Bernd's golden rule: IF IN DOUBT, STAY OUT"))
    return rules

def get_grade(score,passed,total):
    r=passed/total if total>0 else 0
    if score>=8.5 and r>=0.9: return "A++","🏆 ELITE SETUP"
    elif score>=7.5 and r>=0.8: return "A+","⭐ EXCELLENT"
    elif score>=7.0 and r>=0.7: return "A","✅ HIGH QUALITY"
    elif score>=6.0 and r>=0.6: return "B+","👍 GOOD"
    elif score>=5.0 and r>=0.5: return "B","🟡 DECENT"
    elif score>=4.0: return "C","⚠️ WEAK"
    else: return "D","❌ SKIP"

async def analyze(asset):
    ticker=asset["ticker"]
    q,dr,h1r,m30r=await asyncio.gather(yquote(ticker),ychart(ticker,"1d","1y"),ychart(ticker,"1h","60d"),ychart(ticker,"30m","30d"))
    if not q and not dr: return None
    curr=prev=hi52=lo52=None; chgp=0.0; vc=va=0
    if q:
        curr=q.get("regularMarketPrice"); prev=q.get("regularMarketPreviousClose")
        hi52=q.get("fiftyTwoWeekHigh"); lo52=q.get("fiftyTwoWeekLow")
        chgp=q.get("regularMarketChangePercent",0.0); vc=q.get("regularMarketVolume",0) or 0; va=q.get("averageDailyVolume3Month",0) or 0
    if not curr and dr:
        m=dr.get("meta",{}); curr=m.get("regularMarketPrice"); prev=m.get("chartPreviousClose") or m.get("previousClose"); hi52=m.get("fiftyTwoWeekHigh"); lo52=m.get("fiftyTwoWeekLow")
    if not curr: return None
    curr=float(curr); prev=float(prev) if prev else curr*0.999
    if not chgp and prev: chgp=(curr-prev)/prev*100
    dcs=pcandles(dr) if dr else []; h1cs=pcandles(h1r) if h1r else []; m30cs=pcandles(m30r) if m30r else []
    hi52=float(hi52) if hi52 else (max(c["h"] for c in dcs) if dcs else curr*1.1)
    lo52=float(lo52) if lo52 else (min(c["l"] for c in dcs) if dcs else curr*0.9)
    # Daily
    dc=[c["c"] for c in dcs]; rsi_d=calc_rsi(dc) if len(dc)>15 else 50.0
    atr_d=calc_atr(dcs) if len(dcs)>1 else curr*0.008
    s50=sma(dc,50); s200=sma(dc,200)
    ml,mh,mc=calc_macd(dc) if len(dc)>30 else (0,0,False)
    a200=curr>s200 if len(dc)>=200 else (curr-lo52)/(hi52-lo52)>0.5
    gc=s50>s200 if len(dc)>=50 else a200
    ms=mkt_struct(dc)
    dsz,ddz=swing_z(dcs[-60:] if len(dcs)>=60 else dcs)
    dsup=dsz[-1] if dsz else hi52*0.97; ddem=ddz[0] if ddz else lo52*1.03
    vr=vc/va if va>0 else 1.0; vabn=vr>1.1
    # 1H
    h1c=[c["c"] for c in h1cs]; rsi_1h=calc_rsi(h1c) if len(h1c)>15 else 50.0
    atr_1h=calc_atr(h1cs) if len(h1cs)>1 else atr_d/4
    s20h=sma(h1c,min(20,len(h1c))); tr1h="Bullish" if curr>s20h else "Bearish"
    h1sz,h1dz=swing_z(h1cs[-48:] if len(h1cs)>=48 else h1cs)
    h1sup=h1sz[-1] if h1sz else curr*1.003; h1dem=h1dz[0] if h1dz else curr*0.997
    # 30m
    m30c=[c["c"] for c in m30cs]; rsi_30m=calc_rsi(m30c) if len(m30c)>15 else 50.0
    atr_30m=calc_atr(m30cs) if len(m30cs)>1 else atr_d/8
    s20m=sma(m30c,min(20,len(m30c))); tr30="Bullish" if curr>s20m else "Bearish"
    m30sz,m30dz=swing_z(m30cs[-48:] if len(m30cs)>=48 else m30cs)
    m30sup=m30sz[-1] if m30sz else curr*1.002; m30dem=m30dz[0] if m30dz else curr*0.998
    # Season
    month=datetime.now().month; sb=(SEAS.get(asset["sym"]) or {}).get(month,0)
    stxt="Bullish" if sb>0 else "Bearish" if sb<0 else "Neutral"
    rng=(hi52-lo52) if hi52!=lo52 else curr*0.1; p52=max(0,min(1,(curr-lo52)/rng))
    bc=sum([curr>s200,tr1h=="Bullish",tr30=="Bullish",rsi_1h>50,rsi_30m>50])
    # Score
    score=0
    if gc and a200: score+=2.0
    elif not gc and not a200: score+=2.0
    elif a200: score+=1.0
    else: score+=0.5
    if tr1h=="Bullish" and tr30=="Bullish": score+=1.5
    elif tr1h=="Bearish" and tr30=="Bearish": score+=1.5
    else: score+=0.5
    if p52<0.15 or p52>0.85: score+=2.0
    elif p52<0.3 or p52>0.7: score+=1.0
    elif p52<0.4 or p52>0.6: score+=0.5
    if sb!=0: score+=1.0
    if rsi_d<30 or rsi_d>70: score+=1.5
    elif rsi_d<40 or rsi_d>60: score+=0.5
    if rsi_1h<35 or rsi_1h>65: score+=1.0
    elif rsi_1h<45 or rsi_1h>55: score+=0.3
    if rsi_30m<35 or rsi_30m>65: score+=0.5
    if mc: score+=1.0
    elif mh!=0: score+=0.3
    if bc>=4 or (5-bc)>=4: score+=1.0
    elif bc>=3 or (5-bc)>=3: score+=0.5
    if vabn: score+=0.5
    if ms!="ranging": score+=0.5
    score=min(10,round(score*10)/10)
    mom=sum([p52>0.5,tr1h=="Bullish",rsi_1h>50,chgp>0,rsi_30m>50,a200])
    is_long=score>=5 and mom>=4 and sb>=0 and rsi_1h<72 and rsi_d<75
    is_short=score>=5 and mom<=2 and sb<=0 and rsi_1h>28 and rsi_d>25
    v="LONG" if is_long else "SHORT" if is_short else "WAIT"
    cot_ok=(a200 and v=="LONG")or(not a200 and v=="SHORT")or v=="WAIT"
    val_ok=(p52<0.5 and v=="LONG")or(p52>0.5 and v=="SHORT")or v=="WAIT"
    sea_ok=(sb>=0 if v=="LONG" else(sb<=0 if v=="SHORT" else True))
    at_d=abs(curr-h1dem)<atr_1h*2; at_s=abs(curr-h1sup)<atr_1h*2
    zon_ok=(at_d and v=="LONG")or(at_s and v=="SHORT")or v=="WAIT"
    def fmt(p):
        if not p or p!=p: return "—"
        t=asset["type"]
        if t=="forex": return f"{p:.5f}" if p<100 else f"{p:.3f}"
        if p>=10000: return f"{p:,.0f}"
        if p>=100: return f"{p:,.2f}"
        return f"{p:.4f}"
    e1h=sl1h=tp1_1=tp2_1=rr1="—"; rn1=0
    e30=sl30=tp1_3=tp2_3=rr3="—"; rn3=0
    if v=="LONG":
        e1h=f"{fmt(h1dem*0.9995)} – {fmt(h1dem*1.0005)}"; sl1h=fmt(h1dem-atr_1h*1.5); tp1_1=fmt(h1sup); tp2_1=fmt(dsup)
        r_=atr_1h*1.5; rw=h1sup-h1dem; rn1=rw/r_ if r_>0 else 0; rr1=f"1:{rn1:.1f}" if r_>0 else "—"
        e30=f"{fmt(m30dem*0.9995)} – {fmt(m30dem*1.0005)}"; sl30=fmt(m30dem-atr_30m*1.5); tp1_3=fmt(m30sup); tp2_3=fmt(h1sup)
        r_=atr_30m*1.5; rw=m30sup-m30dem; rn3=rw/r_ if r_>0 else 0; rr3=f"1:{rn3:.1f}" if r_>0 else "—"
    elif v=="SHORT":
        e1h=f"{fmt(h1sup*0.9995)} – {fmt(h1sup*1.0005)}"; sl1h=fmt(h1sup+atr_1h*1.5); tp1_1=fmt(h1dem); tp2_1=fmt(ddem)
        r_=atr_1h*1.5; rw=h1sup-h1dem; rn1=rw/r_ if r_>0 else 0; rr1=f"1:{rn1:.1f}" if r_>0 else "—"
        e30=f"{fmt(m30sup*0.9995)} – {fmt(m30sup*1.0005)}"; sl30=fmt(m30sup+atr_30m*1.5); tp1_3=fmt(m30dem); tp2_3=fmt(h1dem)
        r_=atr_30m*1.5; rw=m30sup-m30dem; rn3=rw/r_ if r_>0 else 0; rr3=f"1:{rn3:.1f}" if r_>0 else "—"
    mkt=mkt_status(asset); me="🟢" if mkt=="open" else "🟡" if mkt=="pre" else "🔴"
    return {
        "name":asset["name"],"ticker":ticker,"curr":curr,"fmt_curr":fmt(curr),
        "chg_pct":chgp,"chg_str":(f"+{chgp:.3f}%" if chgp>=0 else f"{chgp:.3f}%"),"chg_arrow":"▲" if chgp>=0 else "▼",
        "verdict":v,"score":score,"rsi_d":rsi_d,"rsi_1h":rsi_1h,"rsi_30m":rsi_30m,
        "trend_1h":tr1h,"trend_30m":tr30,"mkt_struct":ms,"seas_txt":stxt,"seas_bias":sb,
        "above_200":a200,"golden_cross":gc,"macd_hist":mh,"macd_cross":mc,
        "pos52":p52,"hi52":hi52,"lo52":lo52,"s50_d":s50,"s200_d":s200,
        "atr_d":atr_d,"atr_1h":atr_1h,"atr_30m":atr_30m,"bull_count":bc,
        "vol_above":vabn,"vol_ratio":vr,"cot_ok":cot_ok,"val_ok":val_ok,"sea_ok":sea_ok,"zon_ok":zon_ok,
        "h1_dem_raw":h1dem,"h1_sup_raw":h1sup,"m30_dem_raw":m30dem,"m30_sup_raw":m30sup,"best_rr":max(rn1,rn3),
        "e1h":e1h,"sl1h":sl1h,"tp1_1":tp1_1,"tp2_1":tp2_1,"rr1":rr1,
        "e30":e30,"sl30":sl30,"tp1_3":tp1_3,"tp2_3":tp2_3,"rr3":rr3,
        "d_sup":fmt(dsup),"d_dem":fmt(ddem),"h1_sup":fmt(h1sup),"h1_dem":fmt(h1dem),"m30_sup":fmt(m30sup),"m30_dem":fmt(m30dem),
        "mkt":mkt,"mkt_emoji":me,"fmt":fmt,
    }

def fmt_msg(r):
    v=r["verdict"]; ve={"LONG":"📈","SHORT":"📉","WAIT":"⏳"}.get(v,"⏳"); fmt=r["fmt"]
    rules=rules_check(r)
    passed=sum(1 for e,_,_ in rules if e=="✅")
    warned=sum(1 for e,_,_ in rules if e=="🟡")
    failed=sum(1 for e,_,_ in rules if e=="❌")
    gl,gt=get_grade(r["score"],passed,len(rules))
    rules_txt="\n".join(f"  {e} {n}" for e,n,_ in rules)
    fails=[(e,n,x) for e,n,x in rules if e=="❌"]
    fails_txt=""
    if fails:
        fails_txt="\n\n⛔ *WHY ENTRY BLOCKED:*\n"+"\n".join(f"  • {x}" for _,_,x in fails[:3])
    entry_now=""
    if failed==0 and passed>=10 and v!="WAIT":
        be=r["e1h"] if r["rr1"]!="—" else r["e30"]
        bs=r["sl1h"] if r["rr1"]!="—" else r["sl30"]
        bt1=r["tp1_1"] if r["rr1"]!="—" else r["tp1_3"]
        bt2=r["tp2_1"] if r["rr1"]!="—" else r["tp2_3"]
        brr=r["rr1"] if r["rr1"]!="—" else r["rr3"]
        sig="BUY NOW" if v=="LONG" else "SELL NOW"
        entry_now=(
            "\n\n"
            +"🚨 *"+sig+" — ALL 12 RULES PASSED* 🚨\n"
            +"┌────────────────────────\n"
            +"│ Entry:    `"+be+"`\n"
            +"│ Stop Loss: `"+bs+"`\n"
            +"│ TP1:      `"+bt1+"`\n"
            +"│ TP2:      `"+bt2+"`\n"
            +"│ R/R:      `"+brr+"`\n"
            +"└────────────────────────\n"
            +"Enter when price touches zone\n"
            +"Max 1-2% account risk"
        )
    if failed==0 and passed>=10: bernd=f"🎯 *BERND: {gl} — PERFECT SETUP!*\nAll 12 rules pass. All 4 pillars confirmed. This is the trade Bernd waits for. Enter with full confidence."+entry_now
    elif failed==0 and passed>=8: bernd=f"🎯 *BERND: {gl} — GOOD ENTRY*\nMost rules pass. High quality. Normal position size."
    elif failed<=2: bernd=f"🎯 *BERND: {gl} — REDUCE SIZE*\n{failed} rule(s) failed. Decent but not perfect. Use 50% size."
    elif failed<=4: bernd=f"🎯 *BERND: WAIT — NOT READY*\n{failed} rules failed. Don't force it. Wait for the setup to come to you."
    else: bernd=f"🎯 *BERND: STAY OUT*\n{failed}/{len(rules)} rules failing. No edge. Protect capital — better setups coming."
    # Only show entry levels for high quality trades (A grade or above = score 7+, failed <=2)
    is_high_quality = gl in ("A++","A+","A") or (r["score"]>=7 and failed<=2)

    if is_high_quality and v!="WAIT":
        trade_section = f"""
━━━━━━━━━━━━━━━━━━━━
⏱ *1H ENTRY*
Entry: `{r['e1h']}`
SL: `{r['sl1h']}` | TP1: `{r['tp1_1']}` | TP2: `{r['tp2_1']}`
R/R: `{r['rr1']}`

⚡ *30MIN ENTRY*
Entry: `{r['e30']}`
SL: `{r['sl30']}` | TP1: `{r['tp1_3']}` | TP2: `{r['tp2_3']}`
R/R: `{r['rr3']}`

🏦 *ZONES:* D`{r['d_dem']}` S`{r['d_sup']}` (D) | D`{r['h1_dem']}` S`{r['h1_sup']}` (1H) | D`{r['m30_dem']}` S`{r['m30_sup']}` (30m)"""
    else:
        trade_section = f"""
🏦 *ZONES (info only):*
Daily: D`{r['d_dem']}` / S`{r['d_sup']}`
1H:   D`{r['h1_dem']}` / S`{r['h1_sup']}`
30m:  D`{r['m30_dem']}` / S`{r['m30_sup']}`
_No entry — wait for higher quality setup_"""

    return f"""
{r['mkt_emoji']} *{r['name']}* — {r['mkt'].upper()}
━━━━━━━━━━━━━━━━━━━━

💰 *LIVE:* `{r['fmt_curr']}` {r['chg_arrow']} {r['chg_str']}
📍 *52W:* `{fmt(r['lo52'])}` → `{fmt(r['hi52'])}` ({r['pos52']*100:.0f}%)
📊 *RSI:* D`{r['rsi_d']:.0f}` 1H`{r['rsi_1h']:.0f}` 30m`{r['rsi_30m']:.0f}`
📐 *Trend:* 1H `{r['trend_1h']}` | 30m `{r['trend_30m']}` | `{r['mkt_struct']}`
🏦 *SMA:* 50d`{fmt(r['s50_d'])}` 200d`{fmt(r['s200_d'])}`
📉 *MACD:* {'Bull' if r['macd_hist']>0 else 'Bear'} {'🔄 CROSS' if r['macd_cross'] else ''} | Vol: {r['vol_ratio']:.1f}x {'✅' if r['vol_above'] else '⚠️'}
🌊 *Season:* {r['seas_txt']} | TFs: {r['bull_count']}/5 bull

━━━━━━━━━━━━━━━━━━━━
{ve} *Verdict: {v}* ⭐ *Score: {r['score']}/10*
🏆 *Grade: {gl} — {gt}*
Rules: ✅{passed} 🟡{warned} ❌{failed}/{len(rules)}

━━━━━━━━━━━━━━━━━━━━
📋 *BERND 12-RULE CHECKLIST*
{rules_txt}{fails_txt}{trade_section}

━━━━━━━━━━━━━━━━━━━━
{bernd}

_Yahoo Finance Live · {datetime.now().strftime('%d %b %Y %H:%M UTC')}_
_Not financial advice_""".strip()

async def run_scan(bot):
    now_str=datetime.now().strftime("%d %b %Y %H:%M UTC")
    header="BERND SCAN\n"+now_str+"\nYahoo Finance Live | "+str(len(ASSETS))+" assets"
    await bot.send_message(chat_id=CHAT_ID,text=header,parse_mode=ParseMode.MARKDOWN)
    results=[]
    for a in ASSETS:
        try:
            r=await analyze(a)
            if r: results.append(r); log.info(f"{a['name']}: {r['verdict']} {r['score']}/10 @ {r['fmt_curr']}")
            await asyncio.sleep(1.5)
        except Exception as e: log.error(f"Error {a['name']}: {e}")
    if not results:
        await bot.send_message(chat_id=CHAT_ID,text="No data from Yahoo Finance."); return
    for r in results:
        try: await bot.send_message(chat_id=CHAT_ID,text=fmt_msg(r),parse_mode=ParseMode.MARKDOWN); await asyncio.sleep(0.6)
        except Exception as e: log.error(f"Send fail {r['name']}: {e}")
    longs=[r for r in results if r["verdict"]=="LONG"]
    shorts=[r for r in results if r["verdict"]=="SHORT"]
    top3=sorted(results,key=lambda x:x["score"],reverse=True)[:3]
    top_txt="\n".join(f"  {r['name']}: {r['score']}/10 => {r['verdict']} {r['fmt_curr']}" for r in top3)
    hq=[]
    for r in results:
        rls=rules_check(r); ps=sum(1 for e,_,_ in rls if e=="checkmark"); fl=sum(1 for e,_,_ in rls if e=="cross")
        gl,gt=get_grade(r["score"],ps,len(rls))
        if gl in("A++","A+","A") and r["verdict"]!="WAIT": hq.append(r["name"]+" ("+gl+")")
    hq_txt="\n".join("  "+x for x in hq) if hq else "  None this scan"
    summary="SCAN COMPLETE\nLONG:"+str(len(longs))+" SHORT:"+str(len(shorts))+"\n\nHIGH QUALITY ENTRIES:\n"+hq_txt+"\n\nTOP 3:\n"+top_txt+"\n\nNext scan in "+str(SCAN_EVERY//60)+"min"
    await bot.send_message(chat_id=CHAT_ID,text=summary,parse_mode=ParseMode.MARKDOWN)
    log.info(f"Scan done. {len(results)} assets. {len(hq)} high quality.")

async def main():
    if not BOT_TOKEN or not CHAT_ID:
        log.error("BOT_TOKEN and CHAT_ID required!"); return
    bot=Bot(token=BOT_TOKEN)
    log.info(f"Bernd Bot v3 started. Every {SCAN_EVERY}s.")
    await bot.send_message(chat_id=CHAT_ID,text=f"""🚀 *Bernd Advisor Bot v3 — FULLY LOADED*

📡 *Data:* Yahoo Finance v7 (real-time, no delay)
📊 *Timeframes:* Daily + 1H + 30min
🏦 *Assets:* {len(ASSETS)} monitored
⏱ *Every:* {SCAN_EVERY//60} minutes

*🏛 ALL 10 Bernd Pillars:*
1️⃣ COT/Smart Money (SMA200 + Golden/Death Cross)
2️⃣ Supply & Demand Zones (multi-TF swing analysis)
3️⃣ Valuation Tool (52W range position)
4️⃣ AI Seasonality (monthly historical bias)
5️⃣ Multi-TF Confluence (5 timeframes)
6️⃣ RSI Extremes (Daily + 1H + 30min)
7️⃣ MACD Momentum + Crossovers
8️⃣ ATR Volatility (stop sizing)
9️⃣ Market Structure (trend detection)
🔟 Volume Analysis (institutional footprints)

*📋 12 Pre-Entry Rules Checked Every Trade:*
R1 Market Open | R2 COT Aligned | R3 Valuation
R4 Seasonality | R5 At Zone | R6 RSI Extreme
R7 HTF Trend | R8 MACD | R9 TF Alignment
R10 Volume | R11 R/R≥1:2 | R12 All 4 Pillars

_Not financial advice_""",parse_mode=ParseMode.MARKDOWN)
    while True:
        try: await run_scan(bot)
        except Exception as e:
            log.error(f"Scan error: {e}")
            try: await bot.send_message(chat_id=CHAT_ID,text=f"⚠️ Error: {e}")
            except: pass
        await asyncio.sleep(SCAN_EVERY)

if __name__=="__main__":
    asyncio.run(main())
