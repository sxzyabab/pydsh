'''目录里的一行与一条连接绑定，以及这一行对外投影出来的样子。

行是目录的存储单位，绑定是一次已认证连接在目录里的位置。同一台设备可以有多条
绑定，投影时把各行与各绑定的在线状态合并成一份对外的设备行。
'''
from .浏览器详情 import 加详情到身份, 合并详情, 同一平台
from .类型 import 造设备行, 造状态, 来源_准入, 来源_网关

__all__=['登录中','已登出','设备行','绑定','新行','合并身份','行投影','是行可列']

登录中='pending'#还没有连接绑定到这一行
已登出='signed-out'#登出已确认，这一行不再对外列出


class 设备行:
    '目录里的一行。身份、属性、登录代次与绑定都在这里'
    __slots__=('身份','最近登录毫秒','离身详情','属性表','登录代次','已连接','占位','待批','绑定集')

    def __init__(自身,身份):
        '新行先是占位的，登录代次为登录中'
        自身.身份=身份
        自身.最近登录毫秒=None
        自身.离身详情=None#最后一个登录绑定离开时留下的页面详情
        自身.属性表={}
        自身.登录代次=登录中
        自身.已连接=False
        自身.占位=True
        自身.待批=set()
        自身.绑定集=set()


class 绑定:
    '一次已认证连接在目录里的位置。行上的登录代次用对象身份区分先后'
    __slots__=('行','登记身份','页面详情','来源','上次设备标识','识别来源','见过网关',
        '已结束','停止','摘听','状态表','连接数')

    def __init__(自身,行,登记身份,来源):
        '来源只有 provider 与 login 两种'
        自身.行=行
        自身.登记身份=登记身份
        自身.页面详情=None
        自身.来源=来源
        自身.上次设备标识=None
        自身.识别来源=None
        自身.见过网关=False
        自身.已结束=False
        自身.停止=None
        自身.摘听=None
        自身.状态表={}
        自身.连接数=0


def 新行(身份):
    '按一份身份建一条新行'
    return 设备行(dict(身份))


def 合并身份(先前,上报):
    '把新报的身份合进旧身份。平台换了，属于旧平台的型号与版本就不再保留'
    平台=上报.get('platform',先前.get('platform'))
    浏览器=上报.get('browser',先前.get('browser'))
    同平台=同一平台(平台,先前.get('platform'))
    型号=上报.get('model')
    if 型号 is None and 同平台:
        型号=先前.get('model')
    平台版本=上报.get('platformVersion')
    if 平台版本 is None and 同平台:
        平台版本=先前.get('platformVersion')
    结果={'id':上报['id'],'kind':上报['kind'],'secure':上报['secure']}
    if 型号 is not None:
        结果['model']=型号
    if 平台 is not None:
        结果['platform']=平台
    if 平台版本 is not None:
        结果['platformVersion']=平台版本
    if 浏览器 is not None:
        版本=浏览器.get('version')
        if 版本 is None:
            先前浏览器=先前.get('browser')
            #同名浏览器的新报省略版本时沿用旧版本号
            if 先前浏览器 is not None and 先前浏览器['name']==浏览器['name']:
                版本=先前浏览器.get('version')
        浏览器行={'name':浏览器['name']}
        if 版本 is not None:
            浏览器行['version']=版本
        结果['browser']=浏览器行
    return 结果


def 行投影(行):
    '把一行与它的绑定合并成对外的一份设备行'
    连接表=list(行.绑定集)
    状态表=[]
    if 行.已连接 is True:
        在线=0
        for 一条 in 连接表:
            if 一条.连接数>0:
                在线=1
                break
        状态表.append(造状态(来源_网关,'live' if 在线==1 else 'disconnected'))
    for 一条 in 连接表:
        for 状态 in 一条.状态表.values():
            状态表.append(dict(状态))
    if len(状态表)==0:
        #一条状态都没有时只报审批侧的位置，不让界面猜
        if 行.登录代次==登录中:
            阶段='pending'
        elif len(连接表)>0:
            阶段='preparing'
        else:
            阶段='unknown'
        状态表.append(造状态(来源_准入,阶段))
    安全=行.身份['secure']
    if len(连接表)>0:
        安全=True
        for 一条 in 连接表:
            if 一条.登记身份.get('secure') is not True:
                安全=False
                break
    展示=行.身份
    #全部是登录绑定时，页面报的展示字段才有资格改写这一行的显示
    只登录=True
    for 一条 in 连接表:
        if 一条.来源!='login':
            只登录=False
            break
    if 只登录:
        详情=行.离身详情
        for 一条 in 连接表:
            if 一条.页面详情 is not None:
                详情=合并详情(一条.页面详情,详情)
        if 详情 is not None:
            展示=加详情到身份(展示,详情)
    return 造设备行(
        展示['id'],展示['kind'],安全,状态表,
        型号=展示.get('model'),平台=展示.get('platform'),平台版本=展示.get('platformVersion'),
        浏览器=展示.get('browser'),最近登录毫秒=行.最近登录毫秒,
        属性表=行.属性表 if len(行.属性表)>0 else None,
    )


def 是行可列(行,有先前可列):
    '这一行要不要出现在所有者可见的列表里'
    if 行.登录代次==已登出:
        return False
    if 行.占位 is not True or len(行.绑定集)==0:
        return True
    for 一条 in 行.绑定集:
        #登录已经被认到别的设备上时，这一格暂时让位给那台设备
        if 有先前可列(一条) is not True:
            return True
    return False
