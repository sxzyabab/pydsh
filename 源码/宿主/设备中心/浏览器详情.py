'''页面上报的展示字段，以及它们进入目录时的优先级。

目录原样显示页面报的平台名；只有型号与系统版本确实属于所显示的平台时才保留。
平台名比较用浏览器登录里的紧凑小写拼法，空格不计。
'''
from .浏览器请求 import 读浏览器型号

__all__=['同一平台','目录浏览器名','读上报','合并详情','加详情到身份']

浏览器显示名={'Edge':'Microsoft Edge','Samsung Internet':'Samsung Internet for Android'}#登录与页面对同一浏览器的两种叫法

平台名上限=128#线路字段的长度上限
型号上限=128
版本上限=32


def 是干净文本(文本,上限):
    '长度不超过上限，且不含控制字符或格式字符。空格与普通标点都允许'
    if not isinstance(文本,str) or 文本=='' or len(文本)>上限:
        return False
    for 字符 in 文本:
        #控制与格式字符能伪造显示顺序，例如零宽连接符与双向控制符
        if not 字符.isprintable():
            return False
    return True


def 是版本号(文本):
    '纯数字与点组成的版本号'
    if not isinstance(文本,str) or 文本=='' or len(文本)>版本上限:
        return False
    for 段 in 文本.split('.'):
        if 段=='' or not 段.isdigit():
            return False
    return True


def 同一平台(左,右):
    '两个平台名是否指同一个平台，都缺席也算相同'
    if 左 is None and 右 is None:
        return True
    if 左 is None or 右 is None:
        return False
    return 左.lower().replace(' ','')==右.lower().replace(' ','')


def 目录浏览器名(名称):
    '把 UA 与 Client Hints 两种叫法归到目录显示名'
    return 浏览器显示名.get(名称,名称)


def 读浏览器(上报):
    '校验上报里的浏览器对象。不合格时返回 None'
    if not isinstance(上报,dict):
        return None
    名称=上报.get('name')
    if not 是干净文本(名称,型号上限):
        return None
    版本=上报.get('version')
    if 版本 is None:
        return {'name':目录浏览器名(名称)}
    if not 是版本号(版本):
        return None
    return {'name':目录浏览器名(名称),'version':版本}


def 读上报(上报):
    '校验并快照一次页面上报。任何一处不合格都整份丢弃，返回 None'
    if not isinstance(上报,dict):
        return None
    平台=上报.get('platform')
    if 平台 is not None and (not 是干净文本(平台,平台名上限) or 平台.strip()==''):
        return None
    平台版本=上报.get('platformVersion')
    if 平台版本 is not None and not 是版本号(平台版本):
        return None
    型号=上报.get('model')
    if 型号 is not None and not 是干净文本(型号,型号上限):
        return None
    浏览器=读浏览器(上报.get('browser'))
    if 上报.get('browser') is not None and 浏览器 is None:
        return None
    平板=上报.get('desktopModeIPad') is True
    #桌面模式平板只在平台确为 iOS 时成立
    if 平板 and not 同一平台(平台,'iOS'):
        return None
    #没有平台就没有平台版本与型号的归属
    if 平台 is None and (型号 is not None or 平台版本 is not None):
        return None
    详情={}
    if 平台 is not None:
        详情['platform']=平台
    if 平台版本 is not None:
        详情['platformVersion']=平台版本
    公布型号=读浏览器型号(型号)
    if 公布型号 is not None:
        详情['model']=公布型号
    if 浏览器 is not None:
        详情['browser']=浏览器
    if 平板:
        详情['desktopModeIPad']=True
    return 详情


def 选浏览器(主,备):
    '同一浏览器的两个版本取更精确的那个'
    if 主 is None:
        return 备
    if 备 is not None and 主['name']==备['name']:
        版本=主.get('version')
        if 版本 is None or str(备.get('version','')).startswith(版本+'.'):
            return 备
    return 主


def 合并详情(当前,先前):
    '后来的上报省略字段时保留先前的，但平台的专属字段不跨平台沿用'
    if 先前 is None:
        return 当前
    平台=当前.get('platform',先前.get('platform'))
    同平台=同一平台(平台,先前.get('platform'))
    型号=当前.get('model') if 'model' in 当前 else (先前.get('model') if 同平台 else None)
    平台版本=当前.get('platformVersion') if 'platformVersion' in 当前 else (
        先前.get('platformVersion') if 同平台 else None)
    浏览器=选浏览器(当前.get('browser'),先前.get('browser'))
    平板=当前.get('desktopModeIPad') if 'desktopModeIPad' in 当前 else (
        先前.get('desktopModeIPad') if 同平台 else None)
    结果={}
    if 平台 is not None:
        结果['platform']=平台
    if 型号 is not None:
        结果['model']=型号
    if 平台版本 is not None:
        结果['platformVersion']=平台版本
    if 浏览器 is not None:
        结果['browser']=浏览器
    if 平板 is True:
        结果['desktopModeIPad']=True
    return 结果


def 加详情到身份(身份,详情):
    '把页面详情叠到登记身份上。平台换了，登录里的型号与系统版本就不再适用'
    平台=详情.get('platform',身份.get('platform'))
    同平台=同一平台(平台,身份.get('platform'))
    型号=(身份.get('model') if 同平台 else None) or 详情.get('model')
    平台版本=(身份.get('platformVersion') if 同平台 else None) or 详情.get('platformVersion')
    浏览器=选浏览器(身份.get('browser'),详情.get('browser'))
    种类=身份['kind']
    #桌面模式的平板浏览器按手机类设备显示
    if 详情.get('desktopModeIPad') is True and 种类 in ('browser','unknown','phone'):
        种类='phone'
    结果={'id':身份['id'],'kind':种类,'secure':身份['secure']}
    if 平台 is not None:
        结果['platform']=平台
    if 型号 is not None:
        结果['model']=型号
    if 平台版本 is not None:
        结果['platformVersion']=平台版本
    if 浏览器 is not None:
        结果['browser']=dict(浏览器)
    return 结果
