'''由 User-Agent 与 Client Hints 读出的设备描述。

页面侧读 navigator.userAgent，宿主侧读登录请求头，两边用的是同一份 UA 规则，
所以规则只放在这里，界面包从这里取用。
'''
import re

__all__=[
    '浏览器设备提示','浏览器标签','平台名表',
    '读浏览器型号','读浏览器用户代理','读浏览器请求信息',
]

浏览器标签=(
    ('Edge',re.compile(r'\bEdg(?:e|A|iOS)?/(\d+(?:\.\d+)*)?',re.IGNORECASE)),
    ('Opera',re.compile(r'\b(?:OPR|OPiOS)/(\d+(?:\.\d+)*)?',re.IGNORECASE)),
    ('Samsung Internet',re.compile(r'\bSamsungBrowser/(\d+(?:\.\d+)*)?',re.IGNORECASE)),
    ('Electron',re.compile(r'\bElectron/(\d+(?:\.\d+)*)?',re.IGNORECASE)),
    ('Firefox',re.compile(r'\b(?:Firefox|FxiOS)/(\d+(?:\.\d+)*)?',re.IGNORECASE)),
    ('Chromium',re.compile(r'\bChromium/(\d+(?:\.\d+)*)?',re.IGNORECASE)),
    ('Chrome',re.compile(r'\b(?:Chrome|CriOS|HeadlessChrome)/(\d+(?:\.\d+)*)?',re.IGNORECASE)),
)

通用型号=re.compile(
    r'^(?:K|unknown|generic|android|mobile|tablet|phone|iPhone|iPad|iPod|Macintosh|MacIntel'
    r'|Linux|wv|arm\w*|aarch64|x86\w*)$',re.IGNORECASE)

平台名表=frozenset(('Windows','iOS','Android','Chrome OS','macOS','Linux'))

浏览器设备提示='Sec-CH-UA-Model, Sec-CH-UA-Platform-Version, Sec-CH-UA-Full-Version-List'#要用的高熵客户端提示

数字版本=re.compile(r'^\d+(?:\.\d+)*$')

品牌到浏览器名=(
    ('Microsoft Edge','Edge'),('Opera','Opera'),('Opera GX','Opera GX'),
    ('Samsung Internet','Samsung Internet'),('DuckDuckGo','DuckDuckGo'),('Brave','Brave'),
    ('Google Chrome','Chrome'),('HeadlessChrome','Chrome'),('Firefox','Firefox'),
    ('Safari','Safari'),('Chromium','Chromium'),
)


def 读浏览器型号(型号):
    '通用占位与残缺的型号不算型号，其余原样交出'
    if not isinstance(型号,str):
        return None
    值=型号.strip()
    if 值=='' or 通用型号.fullmatch(值) is not None:
        return None
    if re.match(r'^(?:rv:|Build/)',值,re.IGNORECASE) is not None:
        return None
    return 值


def 读浏览器用户代理(用户代理):
    '只认 UA 里写明的标记。省略的字段无法由这串文本可靠还原'
    结果={}
    for 名称,模式 in 浏览器标签:
        命中=模式.search(用户代理)
        if 命中 is None:
            continue
        结果['browserName']=名称
        版本=命中.group(1)
        if 版本 is not None:
            #Chrome 的 UA 常把版本写成 a.0.0.0，去掉无意义的尾段
            结果['browserVersion']=re.sub(r'^(\d+)\.0\.0\.0$',r'\1',版本)
        break
    if 'browserName' not in 结果 and re.search(r'\bSafari/',用户代理,re.IGNORECASE) is not None:
        结果['browserName']='Safari'
        版本=re.search(r'\bVersion/(\d+(?:\.\d+)*)',用户代理,re.IGNORECASE)
        if 版本 is not None:
            结果['browserVersion']=版本.group(1)
    _读平台(用户代理,结果)
    if re.search(r'\b(?:SmartTV|Smart-TV|HbbTV|Android TV)\b',用户代理,re.IGNORECASE) is not None:
        结果['formFactor']='tv'
    elif re.search(r'\b(?:Quest|OculusBrowser)\b',用户代理,re.IGNORECASE) is not None:
        结果['formFactor']='xr'
    return 结果


def _读平台(用户代理,结果):
    '按 UA 判断操作系统、设备类别与型号'
    if re.search(r'\b(?:iPhone|iPad|iPod)\b',用户代理,re.IGNORECASE) is not None:
        结果['platform']='iOS'
        结果['formFactor']='tablet' if re.search(r'\biPad\b',用户代理,re.IGNORECASE) else 'mobile'
        版本=re.search(r'\b(?:CPU(?: iPhone)? OS|iPhone OS) ([\d_]+)',用户代理,re.IGNORECASE)
        Safari版本=re.search(r'\bVersion/(\d+)',用户代理)
        if 版本 is not None:
            文本=版本.group(1).replace('_','.')
            新系统=Safari版本 is not None and int(Safari版本.group(1))>=26
            #Safari 26 起 iOS 的 UA 冻结在兼容版本上，那时的系统版本不能当真
            if not (新系统 and int(文本.split('.')[0])<=18):
                结果['osVersion']=文本
        return
    if re.search(r'\bAndroid\b',用户代理,re.IGNORECASE) is not None:
        结果['platform']='Android'
        段=re.search(r'\bAndroid(?:\s+[\d.]+)?;([^)]*)',用户代理,re.IGNORECASE)
        记号=[]
        if 段 is not None:
            for 原文 in 段.group(1).split(';'):
                记号.append(re.sub(r'\s+Build/.*$','',原文,flags=re.IGNORECASE).strip())
        for 候选 in 记号:
            if re.fullmatch(r'U|[a-z]{2}(?:[-_][a-z]{2})?',候选,re.IGNORECASE) is not None:
                continue
            if 读浏览器型号(候选) is None:
                continue
            结果['model']=候选
            break
        版本=re.search(r'\bAndroid\s+([\d.]+)',用户代理,re.IGNORECASE)
        if 版本 is not None:
            #Android 10 的 UA 里型号写成 K 表示占位，此时系统版本不可信
            if not (版本.group(1)=='10' and 'K' in 记号):
                结果['osVersion']=版本.group(1)
        if re.search(r'\bMobile\b',用户代理,re.IGNORECASE) is not None:
            结果['formFactor']='mobile'
        elif re.search(r'\bTablet\b',用户代理,re.IGNORECASE) is not None:
            结果['formFactor']='tablet'
        return
    if re.search(r'\bWindows (?:NT|Phone|CE)\b',用户代理,re.IGNORECASE) is not None:
        结果['platform']='Windows'
        结果['formFactor']='desktop'
        对照={'6.1':'7','6.2':'8','6.3':'8.1'}
        版本=re.search(r'\bWindows NT ([\d.]+)',用户代理,re.IGNORECASE)
        系统版本=None if 版本 is None else 对照.get(版本.group(1))
        if 系统版本 is not None:
            结果['osVersion']=系统版本
        return
    if re.search(r'\bCrOS\b',用户代理,re.IGNORECASE) is not None:
        结果['platform']='Chrome OS'
        结果['formFactor']='desktop'
        构建=re.search(r'\bCrOS \S+ (\d+(?:\.\d+)*)',用户代理,re.IGNORECASE)
        if 构建 is not None:
            结果['osBuild']=构建.group(1)
        return
    if re.search(r'\bMacintosh\b',用户代理,re.IGNORECASE) is not None:
        结果['platform']='macOS'
        结果['formFactor']='desktop'
        版本=re.search(r'\bMac OS X (\d+(?:[_.]\d+)*)',用户代理,re.IGNORECASE)
        if 版本 is not None:
            文本=版本.group(1).replace('_','.')
            #10.15.7 是冻结的兼容版本，报出来会误导
            if 文本!='10.15.7':
                结果['osVersion']=文本
        return
    if re.search(r'\bLinux\b',用户代理,re.IGNORECASE) is not None:
        结果['platform']='Linux'
        结果['formFactor']='desktop'


def _取头(头表,名):
    '取一个请求头。给了映射就按名查，值必须是字符串'
    if hasattr(头表,'get') and not isinstance(头表,dict):
        值=头表.get(名)
        return 值.strip() if isinstance(值,str) else None
    值=头表.get(名) if isinstance(头表,dict) else None
    return 值.strip() if isinstance(值,str) else None


def _取带引号(头表,名):
    '客户端提示的值带引号，取引号里的原文'
    原文=_取头(头表,名)
    if 原文 is None:
        return None
    命中=re.match(r'^"((?:[^"\\]|\\["\\])*)"$',原文)
    if 命中 is None:
        return None
    去转义=re.sub(r'\\(["\\])',r'\1',命中.group(1)).strip()
    return 去转义 if 去转义!='' else None


def _读品牌列(头表,名):
    '客户端提示里的品牌与版本列'
    原文=_取头(头表,名)
    if 原文 is None:
        return None
    列=[]
    for 命中 in re.finditer(r'(?:^|,)\s*"((?:[^"\\]|\\["\\])*)"\s*;\s*v="([^"\\]*)"(?=\s*(?:,|$))',原文):
        品牌=re.sub(r'\\(["\\])',r'\1',命中.group(1))
        版本=命中.group(2)
        if 品牌=='' or 版本=='' or 数字版本.fullmatch(版本) is None:
            continue
        列.append({'brand':品牌,'version':版本})
    return 列


def _选品牌(结果,指定名):
    '按已知品牌表挑一个。指定名时只认那一个'
    for 品牌,名称 in 品牌到浏览器名:
        if 指定名 is not None and 名称!=指定名:
            continue
        全版本=结果.get('fullVersionList')
        基础=结果.get('brands')
        命中=None
        for 项 in 全版本 or ():
            if 项['brand']==品牌:
                命中=项
                break
        if 命中 is None:
            for 项 in 基础 or ():
                if 项['brand']==品牌:
                    命中=项
                    break
        if 命中 is None:
            continue
        全版本号=None
        for 项 in 全版本 or ():
            if 项['brand']==品牌:
                全版本号=项['version']
                break
        return {'name':名称,'version':命中['version'],'fullVersion':全版本号}
    return None


def _读平台版本(平台,版本):
    '把客户端提示里的平台版本折成目录显示的版本'
    if re.match(r'^\d+(?:\.\d+){0,3}$',版本) is None:
        return None
    段=[int(项) for 项 in 版本.split('.')]
    主号=段[0]
    if 平台=='Windows':
        if 主号>=13:
            return '11'
        if 1<=主号<=10:
            return '10'
        if 主号!=0:
            return None
        旧版={1:'7',2:'8',3:'8.1'}
        if len(段)<2:
            return None
        return 旧版.get(段[1])
    if 平台 not in ('Android','macOS','Chrome OS') or 主号==0:
        return None
    while len(段)>1 and 段[-1]==0:
        段.pop()
    return '.'.join(str(项) for 项 in 段)


def _补平台(结果,用户代理信息):
    '客户端提示没给平台时回落到 UA'
    if 'platform' not in 结果 and 'platform' in 用户代理信息:
        结果['platform']=用户代理信息['platform']
        结果['evidence']['platform']='user-agent'
    同平台=结果.get('platform')==用户代理信息.get('platform')
    if 'model' not in 结果 and 同平台 and 'model' in 用户代理信息:
        结果['model']=用户代理信息['model']
        结果['evidence']['model']='user-agent'
    if 结果.get('mobile') is True:
        结果['formFactor']='mobile'
        结果['evidence']['formFactor']='client-hints'
    elif (同平台 or 'platform' not in 用户代理信息) and 'formFactor' in 用户代理信息:
        结果['formFactor']=用户代理信息['formFactor']
        结果['evidence']['formFactor']='user-agent'
    if (结果.get('platformVersion') is not None and 结果['evidence'].get('platform')=='client-hints'
            and 结果.get('platform') is not None):
        系统版本=_读平台版本(结果['platform'],结果['platformVersion'])
        if 系统版本 is not None:
            结果['osVersion']=系统版本
            结果['evidence']['osVersion']='client-hints'
    if 'osVersion' not in 结果 and 同平台 and 'osVersion' in 用户代理信息:
        结果['osVersion']=用户代理信息['osVersion']
        结果['evidence']['osVersion']='user-agent'


def _补浏览器(结果,用户代理信息,品牌):
    '客户端提示的品牌优先，Chromium 这条品牌不覆盖 UA 认出的别的浏览器'
    用品牌=品牌 is not None and (品牌['name']!='Chromium'
        or 'browserName' not in 用户代理信息 or 用户代理信息['browserName']=='Chromium')
    if 用品牌:
        结果['browserName']=品牌['name']
        结果['browserVersion']=品牌['version']
        结果['evidence']['browserName']='client-hints'
        结果['evidence']['browserVersion']='client-hints'
        UA版本=用户代理信息.get('browserVersion')
        #UA 里的完整版本比客户端提示的主版本更精确
        if (品牌['name']==用户代理信息.get('browserName') and UA版本 is not None
                and 品牌['version']==UA版本.split('.')[0] and '.' in UA版本):
            结果['browserVersion']=UA版本
            结果['evidence']['browserVersion']='user-agent'
        return
    if 'browserName' in 用户代理信息:
        结果['browserName']=用户代理信息['browserName']
        结果['evidence']['browserName']='user-agent'
    if 'browserVersion' in 用户代理信息:
        结果['browserVersion']=用户代理信息['browserVersion']
        结果['evidence']['browserVersion']='user-agent'


def 读浏览器请求信息(头表):
    '由请求头读设备描述。原文 UA 与凭据都不进结果'
    结果={'source':'browser','evidence':{},'missing':{}}
    用户代理=_取头(头表,'user-agent') or ''
    用户代理信息=dict(读浏览器用户代理(用户代理))
    #没有浏览器标记的 iOS WebView 可能带着兼容系统版本，那一位不可信
    if 用户代理信息.get('platform')=='iOS' and 'browserName' not in 用户代理信息:
        用户代理信息.pop('osVersion',None)
    平台=_取带引号(头表,'sec-ch-ua-platform')
    if 平台 is not None and 平台 in 平台名表:
        结果['platform']=平台
        结果['evidence']['platform']='client-hints'
    移动=_取头(头表,'sec-ch-ua-mobile')
    if 移动 in ('?0','?1'):
        结果['mobile']=移动=='?1'
        结果['evidence']['mobile']='client-hints'
    型号=读浏览器型号(_取带引号(头表,'sec-ch-ua-model'))
    if 型号 is not None:
        结果['model']=型号
        结果['evidence']['model']='client-hints'
    平台版本=_取带引号(头表,'sec-ch-ua-platform-version')
    if 平台版本 is not None and 数字版本.fullmatch(平台版本) is not None and re.fullmatch(r'0(?:\.0)*',平台版本) is None:
        结果['platformVersion']=平台版本
        结果['evidence']['platformVersion']='client-hints'
    品牌=_读品牌列(头表,'sec-ch-ua')
    if 品牌 is not None:
        结果['brands']=品牌
        结果['evidence']['brands']='client-hints'
    全版本列=_读品牌列(头表,'sec-ch-ua-full-version-list')
    if 全版本列 is not None:
        结果['fullVersionList']=全版本列
        结果['evidence']['fullVersionList']='client-hints'
    _补平台(结果,用户代理信息)
    if 'formFactor' not in 结果 and 'platform' not in 结果 and re.search(r'\bMobile\b',用户代理,re.IGNORECASE) is not None:
        结果['formFactor']='mobile'
        结果['evidence']['formFactor']='user-agent'
    是Chrome=用户代理信息.get('browserName') in ('Chrome','Chromium')
    指定名=None if 是Chrome else 用户代理信息.get('browserName')
    品牌命中=_选品牌(结果,指定名)
    _补浏览器(结果,用户代理信息,品牌命中)
    要Chrome版本=(品牌命中 is not None and (品牌命中['name']=='Chromium'
        or (品牌命中['name']=='Chrome' and 品牌命中['fullVersion'] is None)))
    if 用户代理信息.get('browserName')=='Chrome' and 要Chrome版本:
        全版本=None
        for 项 in 结果.get('fullVersionList') or ():
            if 项['brand']=='Chromium':
                全版本=项['version']
                break
        if 全版本 is not None:
            结果['browserVersion']=全版本
            结果['evidence']['browserVersion']='client-hints'
    有浏览器标记=('browserName' in 用户代理信息
        or re.search(r'\bMozilla/',用户代理,re.IGNORECASE) is not None)
    结果['hasBrowserUserAgent']=有浏览器标记
    if 用户代理信息.get('osBuild') is not None and 结果.get('platform')==用户代理信息.get('platform'):
        结果['osBuild']=用户代理信息['osBuild']
    for 字段 in ('platform','browserName','browserVersion','osVersion','formFactor','model','mobile',
            'brands','platformVersion','fullVersionList'):
        if 字段 not in 结果:
            结果['missing'][字段]='unavailable'
    return 结果
