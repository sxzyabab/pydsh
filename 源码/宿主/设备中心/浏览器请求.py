'''由 User-Agent 与 Client Hints 读出的设备描述。

页面侧读 navigator.userAgent，宿主侧读登录请求头，两边用的是同一份 UA 规则，
所以规则只放在这里，界面包从这里取用。
'''
from __future__ import annotations
lazy import re
lazy from .类型 import 用户代理描述,浏览器品牌,浏览器描述,设备浏览器

__all__=[
    '浏览器设备提示','浏览器标签','平台名表',
    '浏览器请求工具',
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


class 浏览器请求工具:
    '由 User-Agent 与 Client Hints 读出设备描述'
    @staticmethod
    def 读浏览器型号(型号:object)->str|None:
        '通用占位与残缺的型号不算型号，其余原样交出'
        if not isinstance(型号,str):
            return None
        值=型号.strip()
        if 值=='' or 通用型号.fullmatch(值) is not None:
            return None
        if re.match(r'^(?:rv:|Build/)',值,re.IGNORECASE) is not None:
            return None
        return 值

    @staticmethod
    def 读浏览器用户代理(用户代理:str)->用户代理描述:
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
        elif re.search(r'\bAndroid\b',用户代理,re.IGNORECASE) is not None:
            结果['platform']='Android'
            段=re.search(r'\bAndroid(?:\s+[\d.]+)?;([^)]*)',用户代理,re.IGNORECASE)
            记号=[]
            if 段 is not None:
                for 原文 in 段.group(1).split(';'):
                    记号.append(re.sub(r'\s+Build/.*$','',原文,flags=re.IGNORECASE).strip())
            for 候选 in 记号:
                if re.fullmatch(r'U|[a-z]{2}(?:[-_][a-z]{2})?',候选,re.IGNORECASE) is not None:
                    continue
                if 浏览器请求工具.读浏览器型号(候选) is None:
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
        elif re.search(r'\bWindows (?:NT|Phone|CE)\b',用户代理,re.IGNORECASE) is not None:
            结果['platform']='Windows'
            结果['formFactor']='desktop'
            对照={'6.1':'7','6.2':'8','6.3':'8.1'}
            版本=re.search(r'\bWindows NT ([\d.]+)',用户代理,re.IGNORECASE)
            系统版本=None if 版本 is None else 对照.get(版本.group(1))
            if 系统版本 is not None:
                结果['osVersion']=系统版本
        elif re.search(r'\bCrOS\b',用户代理,re.IGNORECASE) is not None:
            结果['platform']='Chrome OS'
            结果['formFactor']='desktop'
            构建=re.search(r'\bCrOS \S+ (\d+(?:\.\d+)*)',用户代理,re.IGNORECASE)
            if 构建 is not None:
                结果['osBuild']=构建.group(1)
        elif re.search(r'\bMacintosh\b',用户代理,re.IGNORECASE) is not None:
            结果['platform']='macOS'
            结果['formFactor']='desktop'
            版本=re.search(r'\bMac OS X (\d+(?:[_.]\d+)*)',用户代理,re.IGNORECASE)
            if 版本 is not None:
                文本=版本.group(1).replace('_','.')
                #10.15.7 是冻结的兼容版本，报出来会误导
                if 文本!='10.15.7':
                    结果['osVersion']=文本
        elif re.search(r'\bLinux\b',用户代理,re.IGNORECASE) is not None:
            结果['platform']='Linux'
            结果['formFactor']='desktop'
        if re.search(r'\b(?:SmartTV|Smart-TV|HbbTV|Android TV)\b',用户代理,re.IGNORECASE) is not None:
            结果['formFactor']='tv'
        elif re.search(r'\b(?:Quest|OculusBrowser)\b',用户代理,re.IGNORECASE) is not None:
            结果['formFactor']='xr'
        浏览器名=结果['browserName'] if 'browserName' in 结果 else None
        浏览器版本=结果['browserVersion'] if 'browserVersion' in 结果 else None
        平台=结果['platform'] if 'platform' in 结果 else None
        系统版本=结果['osVersion'] if 'osVersion' in 结果 else None
        系统构建=结果['osBuild'] if 'osBuild' in 结果 else None
        形态=结果['formFactor'] if 'formFactor' in 结果 else None
        型号=结果['model'] if 'model' in 结果 else None
        return 用户代理描述(浏览器名,浏览器版本,平台,系统版本,系统构建,形态,型号)

    @staticmethod
    def 取头(头表:object,名:str)->str|None:
        '取一个请求头。值必须是字符串'
        if type(头表) is not dict or 名 not in 头表:
            return None
        值=头表[名]
        return 值.strip() if isinstance(值,str) else None

    @staticmethod
    def 取带引号(头表:object,名:str)->str|None:
        '客户端提示的值带引号，取引号里的原文'
        原文=浏览器请求工具.取头(头表,名)
        if 原文 is None:
            return None
        命中=re.match(r'^"((?:[^"\\]|\\["\\])*)"$',原文)
        if 命中 is None:
            return None
        去转义=re.sub(r'\\(["\\])',r'\1',命中.group(1)).strip()
        return 去转义 if 去转义!='' else None

    @staticmethod
    def 读品牌列(头表:object,名:str)->list|None:
        '客户端提示里的品牌与版本列'
        原文=浏览器请求工具.取头(头表,名)
        if 原文 is None:
            return None
        列=[]
        for 命中 in re.finditer(r'(?:^|,)\s*"((?:[^"\\]|\\["\\])*)"\s*;\s*v="([^"\\]*)"(?=\s*(?:,|$))',原文):
            品牌=re.sub(r'\\(["\\])',r'\1',命中.group(1))
            版本=命中.group(2)
            if 品牌=='' or 版本=='' or 数字版本.fullmatch(版本) is None:
                continue
            列.append(浏览器品牌(品牌,版本))
        return 列

    @staticmethod
    def 读浏览器请求信息(头表:object)->浏览器描述:
        '由请求头读设备描述。原文 UA 与凭据都不进结果'
        结果={'source':'browser','evidence':{},'missing':{}}
        用户代理=浏览器请求工具.取头(头表,'user-agent')
        if 用户代理 is None:
            用户代理=''
        用户代理信息=浏览器请求工具.读浏览器用户代理(用户代理)
        #没有浏览器标记的 iOS WebView 可能带着兼容系统版本，那一位不可信
        if 用户代理信息.平台=='iOS' and 用户代理信息.浏览器名 is None:
            用户代理信息=用户代理描述(
                用户代理信息.浏览器名,用户代理信息.浏览器版本,用户代理信息.平台,None,
                用户代理信息.系统构建,用户代理信息.形态,用户代理信息.型号,
            )
        平台=浏览器请求工具.取带引号(头表,'sec-ch-ua-platform')
        if 平台 is not None and 平台 in 平台名表:
            结果['platform']=平台
            结果['evidence']['platform']='client-hints'
        移动=浏览器请求工具.取头(头表,'sec-ch-ua-mobile')
        if 移动 in ('?0','?1'):
            结果['mobile']=移动=='?1'
            结果['evidence']['mobile']='client-hints'
        型号=浏览器请求工具.读浏览器型号(浏览器请求工具.取带引号(头表,'sec-ch-ua-model'))
        if 型号 is not None:
            结果['model']=型号
            结果['evidence']['model']='client-hints'
        平台版本=浏览器请求工具.取带引号(头表,'sec-ch-ua-platform-version')
        if 平台版本 is not None and 数字版本.fullmatch(平台版本) is not None and re.fullmatch(r'0(?:\.0)*',平台版本) is None:
            结果['platformVersion']=平台版本
            结果['evidence']['platformVersion']='client-hints'
        品牌列=浏览器请求工具.读品牌列(头表,'sec-ch-ua')
        if 品牌列 is not None:
            结果['brands']=品牌列
            结果['evidence']['brands']='client-hints'
        全版本列=浏览器请求工具.读品牌列(头表,'sec-ch-ua-full-version-list')
        if 全版本列 is not None:
            结果['fullVersionList']=全版本列
            结果['evidence']['fullVersionList']='client-hints'
        用户代理信息甲=用户代理信息
        if 'platform' not in 结果 and 用户代理信息甲.平台 is not None:
            结果['platform']=用户代理信息甲.平台
            结果['evidence']['platform']='user-agent'
        结果平台=结果['platform'] if 'platform' in 结果 else None
        同平台=结果平台==用户代理信息甲.平台
        if 'model' not in 结果 and 同平台 and 用户代理信息甲.型号 is not None:
            结果['model']=用户代理信息甲.型号
            结果['evidence']['model']='user-agent'
        if 'mobile' in 结果 and 结果['mobile'] is True:
            结果['formFactor']='mobile'
            结果['evidence']['formFactor']='client-hints'
        elif (同平台 or 用户代理信息甲.平台 is None) and 用户代理信息甲.形态 is not None:
            结果['formFactor']=用户代理信息甲.形态
            结果['evidence']['formFactor']='user-agent'
        if ('platformVersion' in 结果 and 结果['platformVersion'] is not None
                and 'platform' in 结果['evidence'] and 结果['evidence']['platform']=='client-hints'
                and 'platform' in 结果 and 结果['platform'] is not None):
            平台名=结果['platform']
            版本=结果['platformVersion']
            系统版本=None
            if re.match(r'^\d+(?:\.\d+){0,3}$',版本) is not None:
                段=[int(项) for 项 in 版本.split('.')]
                主号=段[0]
                if 平台名=='Windows':
                    if 主号>=13:
                        系统版本='11'
                    elif 1<=主号<=10:
                        系统版本='10'
                    elif 主号==0:
                        旧版={1:'7',2:'8',3:'8.1'}
                        if len(段)>=2:
                            系统版本=旧版.get(段[1])
                elif 平台名 in ('Android','macOS','Chrome OS') and 主号!=0:
                    while len(段)>1 and 段[-1]==0:
                        段.pop()
                    系统版本='.'.join(str(项) for 项 in 段)
            if 系统版本 is not None:
                结果['osVersion']=系统版本
                结果['evidence']['osVersion']='client-hints'
        if 'osVersion' not in 结果 and 同平台 and 用户代理信息甲.系统版本 is not None:
            结果['osVersion']=用户代理信息甲.系统版本
            结果['evidence']['osVersion']='user-agent'
        if 'formFactor' not in 结果 and 'platform' not in 结果 and re.search(r'\bMobile\b',用户代理,re.IGNORECASE) is not None:
            结果['formFactor']='mobile'
            结果['evidence']['formFactor']='user-agent'
        是Chrome=用户代理信息.浏览器名 in ('Chrome','Chromium')
        指定名=None if 是Chrome else 用户代理信息.浏览器名
        品牌命中=None
        for 品牌,名称 in 品牌到浏览器名:
            if 指定名 is not None and 名称!=指定名:
                continue
            全版本=结果['fullVersionList'] if 'fullVersionList' in 结果 else ()
            基础=结果['brands'] if 'brands' in 结果 else ()
            命中=None
            for 一项 in 全版本:
                if 一项.品牌==品牌:
                    命中=一项
                    break
            if 命中 is None:
                for 一项 in 基础:
                    if 一项.品牌==品牌:
                        命中=一项
                        break
            if 命中 is None:
                continue
            全版本号=None
            for 一项 in 全版本:
                if 一项.品牌==品牌:
                    全版本号=一项.版本
                    break
            品牌命中=(设备浏览器(名称,命中.版本),全版本号)
            break
        选中品牌=None
        选中全版本=None
        if 品牌命中 is not None:
            选中品牌,选中全版本=品牌命中
        品牌=选中品牌
        用品牌=品牌 is not None and (品牌.名称!='Chromium'
            or 用户代理信息.浏览器名 is None or 用户代理信息.浏览器名=='Chromium')
        if 用品牌:
            结果['browserName']=品牌.名称
            结果['browserVersion']=品牌.版本
            结果['evidence']['browserName']='client-hints'
            结果['evidence']['browserVersion']='client-hints'
            UA版本=用户代理信息.浏览器版本
            #UA 里的完整版本比客户端提示的主版本更精确
            if (品牌.名称==用户代理信息.浏览器名 and UA版本 is not None
                    and 品牌.版本==UA版本.split('.')[0] and '.' in UA版本):
                结果['browserVersion']=UA版本
                结果['evidence']['browserVersion']='user-agent'
        else:
            if 用户代理信息.浏览器名 is not None:
                结果['browserName']=用户代理信息.浏览器名
                结果['evidence']['browserName']='user-agent'
            if 用户代理信息.浏览器版本 is not None:
                结果['browserVersion']=用户代理信息.浏览器版本
                结果['evidence']['browserVersion']='user-agent'
        要Chrome版本=(选中品牌 is not None and (选中品牌.名称=='Chromium'
            or (选中品牌.名称=='Chrome' and 选中全版本 is None)))
        if 用户代理信息.浏览器名=='Chrome' and 要Chrome版本:
            全版本=None
            全版本列=结果['fullVersionList'] if 'fullVersionList' in 结果 else ()
            for 一项 in 全版本列:
                if 一项.品牌=='Chromium':
                    全版本=一项.版本
                    break
            if 全版本 is not None:
                结果['browserVersion']=全版本
                结果['evidence']['browserVersion']='client-hints'
        有浏览器标记=(用户代理信息.浏览器名 is not None
            or re.search(r'\bMozilla/',用户代理,re.IGNORECASE) is not None)
        结果平台=结果['platform'] if 'platform' in 结果 else None
        系统构建=None
        if 用户代理信息.系统构建 is not None and 结果平台==用户代理信息.平台:
            系统构建=用户代理信息.系统构建
        品牌=tuple(结果['brands']) if 'brands' in 结果 else ()
        全版本=tuple(结果['fullVersionList']) if 'fullVersionList' in 结果 else ()
        移动=结果['mobile'] if 'mobile' in 结果 else None
        return 浏览器描述(
            结果平台,
            结果['model'] if 'model' in 结果 else None,
            结果['platformVersion'] if 'platformVersion' in 结果 else None,
            结果['osVersion'] if 'osVersion' in 结果 else None,
            系统构建,
            结果['formFactor'] if 'formFactor' in 结果 else None,
            结果['browserName'] if 'browserName' in 结果 else None,
            结果['browserVersion'] if 'browserVersion' in 结果 else None,
            移动,品牌,全版本,有浏览器标记,
        )
