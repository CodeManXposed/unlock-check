#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全球流媒体与 AI 出口检测 | Python 3.8+ / curl 7.68+
只请求公开网页，不使用帐号、浏览器 Cookie 或 API Key。网络结果随时可能变化。
示例
  python3 unlock.py
  python3 unlock.py --compare
  python3 unlock.py --proxy socks5h://127.0.0.1:1080 --group ai
  python3 unlock.py -4 --only netflix,google,yt,chatgpt --json result.json
"""
import argparse
import concurrent.futures as futures
import datetime as dt
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from collections import Counter
from urllib.parse import urlsplit

VERSION = "1.0"
WARP = "socks5h://127.0.0.1:1080"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
GROUPS = dict(diagnostic="地区与 Google", ai="AI 服务", global_media="全球流媒体",
              americas="美洲", europe="欧洲", asia="亚洲", oceania="大洋洲", mea="中东与非洲")
CATALOG = """diagnostic
google|Google 搜索|www.google.com/
yt|YouTube Premium|www.youtube.com/premium?hl=en
bili|哔哩哔哩 IP|api.bilibili.com/x/web-interface/zone
ai
chatgpt|ChatGPT|chatgpt.com/
openai|OpenAI API|api.openai.com/v1/models
claude|Claude|claude.ai/
anthropic|Anthropic API|api.anthropic.com/v1/models
gemini|Gemini|gemini.google.com/app?hl=en
studio|Google AI Studio|aistudio.google.com/
gapi|Gemini API|generativelanguage.googleapis.com/v1beta/models
copilot|Microsoft Copilot|copilot.microsoft.com/
grok|Grok|grok.com/
perplexity|Perplexity|www.perplexity.ai/
poe|Poe|poe.com/
deepseek|DeepSeek|chat.deepseek.com/
mistral|Le Chat|chat.mistral.ai/
meta|Meta AI|www.meta.ai/
global_media
netflix|Netflix|www.netflix.com/
nf1|Netflix · 怪奇物语|www.netflix.com/title/80057281
nf2|Netflix · 绝命毒师|www.netflix.com/title/70143836
nf3|Netflix · 老友记|www.netflix.com/title/70153404
disney|Disney+|www.disneyplus.com/
prime|Prime Video|www.primevideo.com/
max|HBO Max|www.hbomax.com/
apple|Apple TV|tv.apple.com/
spotify|Spotify|www.spotify.com/
crunchyroll|Crunchyroll|www.crunchyroll.com/
dazn|DAZN|www.dazn.com/
paramount|Paramount+|www.paramountplus.com/
tiktok|TikTok|www.tiktok.com/
americas
hulu|Hulu US|www.hulu.com/
peacock|Peacock|www.peacocktv.com/
tubi|Tubi|tubitv.com/
pluto|Pluto TV|pluto.tv/
cbc|CBC Gem|gem.cbc.ca/
crave|Crave|www.crave.ca/
globoplay|Globoplay|globoplay.globo.com/
vix|ViX|vix.com/
europe
bbc|BBC iPlayer|www.bbc.co.uk/iplayer
itv|ITVX|www.itv.com/
ch4|Channel 4|www.channel4.com/
frtv|France TV|www.france.tv/
zdf|ZDF|www.zdf.de/
rtl|RTL+|plus.rtl.de/
rai|RaiPlay|www.raiplay.it/
rtve|RTVE Play|www.rtve.es/play/
svt|SVT Play|www.svtplay.se/
asia
abema|ABEMA|abema.tv/
tver|TVer|tver.jp/
unext|U-NEXT|video.unext.jp/
hulujp|Hulu JP|www.hulu.jp/
radiko|radiko|radiko.jp/area
bahamut|巴哈姆特动画疯|ani.gamer.com.tw/
mytv|myTV SUPER|www.mytvsuper.com/
viu|Viu|www.viu.com/
viki|Rakuten Viki|www.viki.com/
iqiyi|iQIYI 国际|www.iq.com/
hotstar|JioHotstar|www.hotstar.com/
wavve|Wavve|www.wavve.com/
oceania
nine|9Now|www.9now.com.au/
abc|ABC iview|iview.abc.net.au/
sbs|SBS On Demand|www.sbs.com.au/ondemand/
stan|Stan|www.stan.com.au/
tvnz|TVNZ+|www.tvnz.co.nz/
mea
dstv|DStv|www.dstv.com/
shahid|Shahid|shahid.mbc.net/
osn|OSN+|osnplus.com/"""
# 地区名单快照只作参考。来源页面会更新，存在地区例外、账户和旅行限制。
POLICY_DATE = "2026-12-18"
SOURCES = {
    "openai": "https://help.openai.com/en/articles/7947663",
    "anthropic": "https://www.anthropic.com/legal/supported-regions",
    "google": "https://ai.google.dev/gemini-api/docs/available-regions",
    "youtube": "https://support.google.com/youtube/answer/6307365?hl=en",
}
REGIONS = {
    "openai": set("""AD AE AF AG AL AM AO AR AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BR BS
        BT BW BZ CA CD CF CG CH CI CL CM CO CR CV CY CZ DE DJ DK DM DO DZ EC EE EG ER ES ET
        FI FJ FM FO FR GA GB GD GE GF GH GL GM GN GP GQ GR GT GW GY HN HR HT HU ID IE IL IN
        IQ IS IT JM JO JP KE KG KH KI KM KN KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA
        MC MD ME MF MG MH MK ML MM MN MQ MR MT MU MV MW MX MY MZ NA NC NE NG NI NL NO NP NR
        NZ OM PA PE PF PG PH PK PL PM PS PT PW PY QA RE RO RS RW SA SB SC SD SE SG SH SI SJ
        SK SL SM SN SO SR SS ST SV SZ TD TF TG TH TJ TL TM TN TO TR TT TV TW TZ UA UG US UY
        UZ VA VC VN VU WF WS YE YT ZA ZM ZW""".split()),
    "anthropic": set("""AD AE AG AL AM AO AR AT AU AZ BA BB BD BE BF BG BH BI BJ BN BO BR BS BT BW BZ CA CD
        CF CG CH CI CL CM CO CR CV CY CZ DE DJ DK DM DO DZ EC EE EG ER ES ET FI FJ FM FR GA
        GB GD GE GH GM GN GQ GR GT GW GY HN HR HT HU ID IE IL IN IQ IS IT JM JO JP KE KG KH
        KI KM KN KR KW KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MG MH MK ML MN MR MT
        MU MV MW MX MY MZ NA NE NG NI NL NO NP NR NZ OM PA PE PG PH PK PL PS PT PW PY QA RO
        RS RW SA SB SC SD SE SG SI SK SL SM SN SO SR SS ST SV SZ TD TG TH TJ TL TM TN TO TR
        TT TV TW TZ UA UG US UY UZ VA VC VN VU WS ZA ZM ZW""".split()),
    "google": set("""AD AE AG AI AL AM AO AQ AR AS AT AU AW AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ
        BR BS BT BW BZ CA CC CD CF CG CH CI CK CL CM CO CR CV CW CX CY CZ DE DJ DK DM DO DZ
        EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GQ GR GS GT
        GU GW GY HM HN HR HT HU ID IE IL IM IN IO IQ IS IT JE JM JO JP KE KG KH KI KM KN KR
        KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MG MH MK ML MN MP MR MS MT MU
        MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PG PH PK PL PM PN PR PS
        PT PW PY QA RE RO RS RW SA SB SC SD SE SG SH SI SK SL SM SN SO SR SS ST SV SY SZ TC
        TD TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF
        WS XK YE ZA ZM ZW""".split()),
    "youtube": set("""AE AR AS AT AU AW AZ BA BD BE BG BH BM BO BR BY CA CH CL CO CR CY CZ DE DK DO DZ EC
        EE EG ES FI FR GB GE GF GH GP GR GT GU HK HN HR HU ID IE IL IN IQ IS IT JM JO JP KE
        KH KR KW KY KZ LA LB LI LK LT LU LV LY MA MK MP MT MX MY NG NI NL NO NP NZ OM PA PE
        PF PG PH PK PL PR PT PY QA RE RO RS SA SE SG SI SK SN SV TC TH TN TR TW TZ UA UG US
        UY VE VI VN YE ZA ZW""".split()),
}
POLICY = dict(chatgpt="openai", openai="openai", claude="anthropic", anthropic="anthropic",
              studio="google", gapi="google", yt="youtube")
# 区域版的目标市场标签，不作为封锁证据。
MARKET = {key: c for c, keys in [
    ("US","hulu peacock"), ("CA","cbc crave"), ("GB","bbc itv ch4"), ("FR","frtv"),
    ("DE","zdf rtl"), ("IT","rai"), ("ES","rtve"), ("SE","svt"), ("JP","abema tver unext hulujp radiko"),
    ("TW","bahamut"), ("HK","mytv"), ("IN","hotstar"), ("KR","wavve"),
    ("AU","nine abc sbs stan"), ("NZ","tvnz"), ("BR","globoplay")
] for key in keys.split()}
SITES = {}
for line in CATALOG.splitlines():
    if "|" not in line:
        group = line
    else:
        key, label, host = line.split("|")
        SITES[key] = (group, label, "https://" + host)

ERRORS = {5:"代理解析失败",6:"域名解析失败",7:"无法连接",18:"响应不完整",
          28:"超时",35:"TLS 握手失败",47:"跳转过多",52:"空响应",56:"连接中断",
          60:"TLS 证书错误",63:"响应超过上限",97:"代理握手失败"}
def fetch(url, proxy, args, follow=True):
    # 禁用用户 curlrc 及环境代理。即使显式代理不可用，也绝不偷偷退回直连。
    cmd = ["curl","-q","-sS","--compressed","--proto","=https","--proto-redir","=https",
           "--noproxy","" if proxy else "*","--proxy",proxy or "",
           "--max-time",str(args.timeout),"--connect-timeout",str(min(args.timeout,5)),
           "--max-filesize","8388608","-H","Accept-Language: en-US,en;q=0.8",
           "-A",UA,"-w","\n%{http_code}\t%{time_total}\t%{url_effective}\t%{redirect_url}"]
    if follow:
        cmd.extend(["-L","--max-redirs","5","-b",""])
    if args.ip and not proxy:
        cmd.append("-"+args.ip)
    try:
        p = subprocess.run(cmd+[url],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                           timeout=args.timeout+3,stdin=subprocess.DEVNULL)
        body, _, meta = p.stdout.rpartition(b"\n")
        code, seconds, final, redirect = meta.decode("utf-8","replace").split("\t",3)
        return (int(code), round(float(seconds)*1000), redirect or final,
                body[:8388608].decode("utf-8","replace"), p.returncode)
    except subprocess.TimeoutExpired:
        return (0, args.timeout*1000, url, "", 28)
    except (ValueError, OSError):
        return (0, 0, url, "", -1)

def pick(pattern, s, default=""):
    match = re.search(pattern, s)
    return match.group(1) if match else default

def safe(s):
    return "".join(c for c in str(s) if not unicodedata.category(c).startswith("C"))[:55]

def trace(proxy, args):
    result = {"ip":"?", "country":"?", "colo":"?", "warp":"?", "source":"未知"}
    for url in ("https://www.cloudflare.com/cdn-cgi/trace", "https://ipinfo.io/json"):
        code, _, _, body, err = fetch(url, proxy, args)
        if code != 200 or err:
            continue
        try:
            if "trace" in url:
                d = dict(l.split("=",1) for l in body.splitlines() if "=" in l)
                cc, source = d["loc"], "Cloudflare"
            else:
                d = json.loads(body)
                cc, source = d["country"], "IPinfo"
            ip = ipaddress.ip_address(d["ip"])
            if not re.fullmatch("[A-Z]{2}",cc):
                continue
            result.update(ip="已隐藏" if args.mask_ip else str(ip), country=cc,
                          family="IPv"+str(ip.version), source=source,
                          colo=safe(d.get("colo","?")),warp=safe(d.get("warp","?")))
            break
        except (KeyError, TypeError, ValueError):
            pass
    return result

# 标签按证据强度区分。只有站点返回明确提示时才标为地区限制。
def classify(k, code, url, body, err):
    if err:
        return "网络异常", ERRORS.get(err,"curl "+str(err))
    parsed = urlsplit(url)
    path, host = parsed.path.lower(), parsed.hostname or ""
    text = body.lower()
    title = pick(r"(?is)<title\b[^>]*>(.{0,200}?)</title>",body).strip().lower()
    if k=="google" and host in ("www.google.com.hk","google.com.hk"):
        return "疑似送中", "跳转 .com.hk" + ("，hkredirect" if "hkredirect" in url else "")
    if path.startswith("/sorry/") or "our systems have detected unusual traffic" in text:
        return "需验证", "Google 异常流量验证"
    if (title.startswith(("just a moment","attention required","verify you are human","security verification"))
        or "/cdn-cgi/challenge-platform/" in text[:15000] and "_cf_chl_opt" in text
        or "challenges.cloudflare.com" in text and code==403
        or "captcha" in path or "enable javascript and cookies to continue" in text[:3000]
        or code==202 and "challenge" in text):
        return "需验证", "浏览器或人机验证"
    if code==429:
        return "限流","请求频率受限"
    if k=="yt" and ("premium is not available in your country" in text
                    or "premium is not available in your location" in text
                    or "premium is not available in your region" in text):
        return "地区限制","Premium 明示当地不可用"
    if (any(x in path for x in ["/currently-unavailable-in-your-location","/unsupported-country",
            "/unsupported-region","/region-blocked","/geo-blocked","/geo.html","/no-service/",
            "/not-available-in-your-country","/unavailable-in-your-region"])
        or "unavailable in your region" in title or "not available in your country" in title
        or host=="www.anthropic.com" and k=="claude" and "supported" in path
        or k=="studio" and "available-regions" in path):
        return "地区限制","跳转至地区提示页"
    if ("unsupported_country_region_territory" in text or "unsupported_country" in path
        or '"type":"forbidden_region"' in text or "user location is not supported" in text[:3000]
        or "services are not available in your country" in text[:5000]):
        return "地区限制","接口返回地区限制"
    if code==451:
        return "拒绝访问","HTTP 451 法律限制"
    if k=="gapi" and code==403 and "permission denied on the service" in text:
        return "拒绝访问","匿名 API 请求被拒，原因未明"
    if k in ("openai","anthropic","gapi") and code in (400,401,403):
        if any(w in text for w in ["authentication_error","missing bearer","api key not valid",
                                  "api_key_invalid","unregistered callers","missing api key","api key is missing"]):
            return "需密钥","已到鉴权层，未调用模型"
    if code in (401,403,406):
        return "拒绝访问","无法确定是否因地区受限"
    if code==404 and k in ("nf1","nf2","nf3"):
        return "未判定","片页 404，可能已下架"
    if 300<=code<400:
        return "跳转",safe(host)
    if code!=200:
        return "未判定","HTTP "+str(code)
    if not body.strip():
        return "未判定","空白页面"
    if k=="bili":
        try:
            data=json.loads(body)["data"]
            if data.get("country"):
                return "定位",safe(data["country"]+" "+(data.get("city") or ""))
        except (ValueError,KeyError,TypeError,AttributeError):
            pass
        return "未判定","无地区数据"
    if k=="google":
        if title=="google" or "google search" in title:
            return "可访问","未发现香港跳转"
        return "未判定","未识别页面"
    if k=="yt":
        cc=pick(r'"GL"\s*:\s*"([A-Z]{2})"',body)
        if "sign in to confirm you" in text:
            return "需验证","YouTube 要求确认身份"
        price=pick(r'(?i)plans starting (?:from|at) ([^"<>·•]{1,24}?)/month',body)
        if price:
            return "有报价","GL="+(cc or "?")+" · "+safe(price)+"/月起，未付款"
        if '"text":"try it free"' in text or '"text":"get youtube premium"' in text or '"text":"start trial"' in text:
            return "有订阅入口","页面 GL="+(cc or "?")+"，未付款"
        return "仅网页","页面 GL="+(cc or "?")+"，订阅未确认"
    if k.startswith("nf") or k=="netflix":
        cc=pick(r'"requestCountry"\s*:\s*\{[^{}]{0,350}?"id"\s*:\s*"([A-Z]{2})"',body)
        if not cc:
            cc=pick(r"^/([a-z]{2})(?:-[a-z]{2})?/",path).upper()
        cc=cc or "?"
        if k=="netflix":
            if '"supportedCountry":"DENY"' in body:
                return "地区限制","Netflix "+cc
            return ("定位" if cc!="?" else "仅网页"), "Netflix "+cc
        flag=pick(r'"metaData"\s*:\s*\{[^{}]{0,180}?"isAvailable"\s*:\s*(true|false)',body)
        if flag:
            return ("片目可用" if flag=="true" else "片目不可用"),cc+" · isAvailable="+flag
        return "未判定",cc+" · 无片目可用标志"
    if k=="chatgpt":
        cc=pick(r'"ip"\s*:\s*"[0-9a-fA-F:.]+"\s*,\s*"country"\s*:\s*"([A-Z]{2})"',body.replace('\\"','"'))
        if cc:
            return "仅网页","站点识别 "+cc+"，未对话"
    if k=="radiko":
        area=pick(r'class="(JP[0-9]{1,2})"',body)
        if area:
            return "定位",area+" · "+safe(pick(r'>([^<]{1,35})</span>',body))
        if "OUT OF JAPAN" in body.upper():
            return "地区限制","日本境外"
        return "未判定","无电台区域码"
    if k in ("prime","globoplay","shahid"):
        cc=pick(r'"(?:countryCode|userCountry)"\s*:\s*"([A-Z]{2,3})"',body)
        if cc:
            return "仅网页","站点地区字段 "+cc
    if k in ("openai","anthropic","gapi"):
        return "未判定","未核实 API 鉴权"
    if "accounts.google.com"==host or path.startswith(("/login","/signin","/sign-in","/auth/login")):
        return "需登录","登录入口"
    if "access denied" in title or "request blocked" in title:
        return "拒绝访问","站点拒绝请求"
    if "エラー" in title or title.startswith(("error","not found","something went wrong")):
        return "未判定","站点错误页面"
    # 只在可见正文中查通用地理限制，不用脚本里的翻译字典作证据。
    if any(w in text for w in ("in your region","in your location","in your country","in your area",
                                "お住まいの地域","日本国外","outside of the united","outside the uk")):
        visible=re.sub(r"(?is)<(script|style|noscript)\b[^>]*>.*?</\1\s*>"," ",text)
        visible=" ".join(re.sub(r"<[^>]{0,2048}>"," ",visible).split())
        if re.search(r"(?:not (?:yet |currently )?(?:available|supported|offered)|unavailable) in your (?:location|region|country|area)|お住まいの地域では.{0,15}(?:できません|利用いただけません)|日本国外から.{0,20}できません",visible[:4000]):
            return "地区提示","网页显示当地不可用提示"
    if not title and len(body)<4096:
        return "未判定","需浏览器加载或空壳页"
    return "仅网页","未验证对话" if SITES[k][0]=="ai" else "未验证播放"

def probe(key,proxy,args):
    group, name, url=SITES[key]
    code, ms, final, body, err=fetch(url,proxy,args,follow=key!="google")
    try:
        status, detail=classify(key,code,final,body,err)
    except (ValueError,TypeError,IndexError,RecursionError):
        status, detail="未判定","响应格式变化"
    return dict(id=key,name=name,group=group,url=url,http=code,ms=ms,status=status,detail=detail)

def region_note(key,cc):
    if key in POLICY and cc!="?":
        if cc=="UA" or (cc=="RU" and key=="yt"):
            return "地区有例外"
        return cc+(" 在名单" if cc in REGIONS[POLICY[key]] else " 未列入")
    if key in MARKET:
        return "目标 "+MARKET[key]
    return ""

def run(keys,proxy,args):
    info=trace(proxy,args)
    route="代理" if proxy else "直连"
    if not args.quiet:
        print("{} · {} {} {} · {} {} · WARP={}".format(route,info.get("family",""),
              info["ip"],info["country"],info["source"],info["colo"],info["warp"]),file=sys.stderr)
    rows={}
    with futures.ThreadPoolExecutor(args.jobs) as pool:
        pending={pool.submit(probe,k,proxy,args):k for k in keys}
        for i, task in enumerate(futures.as_completed(pending),1):
            k=pending[task]
            r=task.result()
            r["region_reference"]=region_note(k,info["country"])
            rows[k]=r
            if not args.quiet and sys.stderr.isatty():
                print("\r{} {}/{}  ".format(route,i,len(keys)),end="",file=sys.stderr,flush=True)
    if not args.quiet and sys.stderr.isatty():
        print(file=sys.stderr)
    return dict(route=route,trace=info,checks=[rows[k] for k in keys])

def pad(value,width):
    n=sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in value)
    return value+" "*max(0,width-n)

def color(status, enabled):
    n=32 if status in ("有报价","片目可用","有订阅入口","可访问","定位") else (
        31 if status in ("地区限制","片目不可用","疑似送中","拒绝访问","网络异常") else
        36 if status=="仅网页" else 33)
    s=pad(status,10)
    return "\033[{}m{}\033[0m".format(n,s) if enabled else s

def render(report, colored):
    routes=report["routes"]
    lines=["全球流媒体与 AI 出口检测  "+report["time"],""]
    for r in routes:
        t=r["trace"]
        lines.append("{}  {}  {}  {}  {} {}  WARP={}".format(
            r["route"], t.get("family",""), t["ip"],t["country"],t["source"],t["colo"],t["warp"]))
    if len(routes)==2 and routes[1]["trace"]["warp"]!="on" and routes[1]["trace"]["warp"]!="plus":
        lines.append("提示：第二条线路未确认 WARP，使用其他代理时属正常现象。")
    lines.extend(["","仅网页 = 页面有响应，未验证播放、订阅或对话。需密钥 = 只到鉴权层。",
                  "名单按出口地区估算（"+POLICY_DATE+"）。目标是区域版本标签。两者均非实际解锁结论。"])
    prev=None
    for pair in zip(*(r["checks"] for r in routes)):
        r=pair[0]
        if prev!=r["group"]:
            prev=r["group"]
            lines.extend(["","── "+GROUPS[prev]+" "+("─"*56),
                pad("服务",22)+("线路  " if len(routes)>1 else "")+pad("结果",10)+" HTTP    耗时  "+pad("地区参考",14)+"  依据"])
        for i,item in enumerate(pair):
            lines.append(pad(item["name"] if not i else "",22)
              +(routes[i]["route"]+"  " if len(routes)>1 else "")
              +color(item["status"],colored)+" {:>4} {:>5}ms  ".format(item["http"] or "-",item["ms"])
              +pad(item["region_reference"] or "—",14)+"  "+item["detail"])
    for r in routes:
        samples={x["id"]:x["status"] for x in r["checks"] if x["id"] in ("nf1","nf2","nf3")}
        if len(samples)==3:
            n_ok=list(samples.values()).count("片目可用")
            n_no=list(samples.values()).count("片目不可用")
            lines.append("\n"+r["route"]+" · Netflix 样片  可用 {} / 不可用 {} / 未确认 {}".format(n_ok,n_no,3-n_ok-n_no))
        n=Counter(x["status"] for x in r["checks"])
        lines.append("\n"+r["route"]+" · "+str(sum(n.values()))+" 项  "+"  ".join(k+" "+str(v) for k,v in n.most_common()))
    if len(routes)>1:
        diff=[a["name"] for a,b in zip(routes[0]["checks"],routes[1]["checks"]) if a["status"]!=b["status"]]
        lines.append("\n结果标签有变化："+("、".join(diff) or "无"))
    lines.append("\n耗时 {:.1f}s  ·  匿名请求，不含实际播放、DRM、付费调用或测速。".format(report["seconds"]))
    return "\n".join(lines)

def arguments():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--compare",action="store_true",help="依次测直连和代理，默认本机 WARP 1080")
    p.add_argument("--proxy",metavar="URL",help="单独测代理，可与 --compare 合用。支持 socks5h://、http://、https://")
    fam=p.add_mutually_exclusive_group()
    for n in ("4","6"):
        fam.add_argument("-"+n,action="store_const",dest="ip",const=n,help="直连强制 IPv"+n)
    p.add_argument("--group",help="分组，可用逗号分隔。stream 为全部流媒体，global 为全球平台")
    p.add_argument("--only",help="项目 ID，逗号分隔。netflix 自动带三个片目")
    p.add_argument("--list",action="store_true",help="列出分组、项目 ID 与名称")
    p.add_argument("--jobs",type=int,default=5,help="并发数 1–12，默认 5")
    p.add_argument("--timeout",type=int,default=10,help="单项超时秒数 2–60，默认 10")
    p.add_argument("--json",metavar="FILE",help="导出 JSON，- 表示仅向标准输出写 JSON")
    p.add_argument("--mask-ip",action="store_true",help="隐藏输出和报告中的出口 IP")
    p.add_argument("--no-color",action="store_true")
    p.add_argument("--quiet",action="store_true",help="不显示进度")
    a=p.parse_args()
    if a.list:
        for g in GROUPS:
            print("\n"+g+" · "+GROUPS[g])
            for key,(grp,name,url) in SITES.items():
                if g==grp:
                    print("  %-14s%s"%(key,name))
        return None,None
    if not shutil.which("curl"):
        p.error("请先安装 curl")
    if not (1<=a.jobs<=12 and 2<=a.timeout<=60):
        p.error("jobs 需为 1–12，timeout 需为 2–60")
    if a.compare and not a.proxy:
        a.proxy=WARP
    if a.proxy is not None:
        try:
            u=urlsplit(a.proxy)
            if (u.scheme not in ["socks5","socks5h","http","https"] or not u.hostname or not u.port
                or u.username is not None or u.path not in ("","/") or u.query or u.fragment
                or any(c.isspace() for c in a.proxy)):
                raise ValueError()
        except ValueError:
            p.error("代理格式示例 socks5h://127.0.0.1:1080，仅支持不含凭据的地址")
        if a.ip and not a.compare:
            p.error("-4/-6 仅控制直连，无法指定代理外部 IP 版本")
    def split(s):
        return {x.strip().lower() for x in s.split(",") if x.strip()}
    groups=split(a.group) if a.group else set(GROUPS)
    if "global" in groups:
        groups.remove("global")
        groups.add("global_media")
    if "stream" in groups:
        groups.remove("stream")
        groups.update(set(GROUPS)-{"ai","diagnostic"})
        groups.add("yt_only")
    ids=split(a.only) if a.only else set(SITES)
    if "netflix" in ids:
        ids.update(("nf1","nf2","nf3"))
    unknown=(groups-set(GROUPS)-{"yt_only"}) | (ids-set(SITES))
    if unknown:
        p.error("未知分组或 ID："+", ".join(sorted(unknown))+"。使用 --list 查看")
    keys=[k for k,v in SITES.items() if k in ids and (v[0] in groups or k=="yt" and "yt_only" in groups)]
    if not keys:
        p.error("没有匹配的检测项目")
    return a,keys

def main():
    args,keys=arguments()
    if args is None:
        return 0
    start=time.monotonic()
    report=dict(version=VERSION,time=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        policy_date=POLICY_DATE,sources=SOURCES,routes=[],disclaimer="匿名网络检测，未验证播放、账号或模型调用。")
    for proxy in ([None,args.proxy] if args.compare else [args.proxy]):
        report["routes"].append(run(keys,proxy,args))
    report["seconds"]=round(time.monotonic()-start,2)
    if args.json!="-":
        print(render(report,sys.stdout.isatty() and not args.no_color and "NO_COLOR" not in os.environ))
    if args.json:
        data=json.dumps(report,ensure_ascii=False,indent=2)
        if args.json=="-":
            print(data)
        else:
            with open(args.json,"w",encoding="utf-8") as f:
                f.write(data+"\n")
    if any(all(c["status"]=="网络异常" for c in r["checks"]) for r in report["routes"]):
        return 2
    return 0

if __name__=="__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except OSError as e:
        sys.exit("运行失败："+str(e))

