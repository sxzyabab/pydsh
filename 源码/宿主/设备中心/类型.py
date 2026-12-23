'''目录里的身份、在线状态、目录行与列表。进程内只传这些对象，线路键只出现在从原始与转字典。'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from .异常 import 设备身份非法错误

__all__=[
    '来源_网关','来源_准入','来源保留名',
    '设备浏览器','在线状态','设备身份','设备登录','设备属性项','设备目录行','设备列表',
    '设备中心配置','用户代理描述','浏览器品牌','浏览器描述','浏览器详情',
    '对等主体','在线帧','识别登记柄','属性登记柄','登出提供方','吊销结局','登出失败报告','登出签发结果','登出结果',
    '目录快照事件','设备加入事件','设备绑定事件','设备解绑事件','设备识别事件','设备移除事件',
    '设备观察快照','设备观察更新','设备观察移除','目录观察快照','对等绑定记录',
]


来源_网关='dsh/gateway'#宿主自己的网关在线状态
来源_准入='dsh/admission'#审批与占位状态
来源保留名=(来源_网关,来源_准入)#插件不许用这两个来源名


@数据类(frozen=True)
class 设备浏览器:
    '目录里展示的浏览器名称与版本'
    名称:str
    版本:str|None=None

    @classmethod
    def 从原始(类,数据:object)->设备浏览器:
        '从线路字典读出浏览器'
        if type(数据) is not dict:
            raise 设备身份非法错误('设备浏览器必须是对象','DEVICE_HUB_INVALID_CONFIG')
        if 'name' not in 数据 or not isinstance(数据['name'],str) or 数据['name']=='':
            raise 设备身份非法错误('设备浏览器需要名称','DEVICE_HUB_INVALID_CONFIG')
        版本=None
        if 'version' in 数据 and 数据['version'] is not None:
            版本=数据['version']
        if 版本 is not None and not isinstance(版本,str):
            raise 设备身份非法错误('设备浏览器版本必须是文本','DEVICE_HUB_INVALID_CONFIG')
        return 类(数据['name'],版本)

    def 转字典(自身)->dict:
        '写成线路字典。没有版本时省略该键'
        结果={'name':自身.名称}
        if 自身.版本 is not None:
            结果['version']=自身.版本
        return 结果


@数据类(frozen=True)
class 在线状态:
    '一条在线状态。流标识只给插件登记的在线流'
    来源:str
    状态:str
    流标识:str|None=None

    def 转字典(自身)->dict:
        '写成线路字典。没有流标识时省略该键'
        结果={'source':自身.来源,'status':自身.状态}
        if 自身.流标识 is not None:
            结果['streamId']=自身.流标识
        return 结果


@数据类(frozen=True)
class 设备身份:
    '一台设备对外展示的身份'
    标识:str
    种类:str
    安全:bool
    型号:str|None=None
    平台:str|None=None
    平台版本:str|None=None
    浏览器:设备浏览器|None=None

    @classmethod
    def 从原始(类,数据:object)->设备身份:
        '从线路字典读出身份'
        if type(数据) is not dict:
            raise 设备身份非法错误('设备身份必须是对象','DEVICE_HUB_INVALID_CONFIG')
        if 'id' not in 数据 or not isinstance(数据['id'],str) or 数据['id']=='':
            raise 设备身份非法错误('设备身份需要标识','DEVICE_HUB_INVALID_CONFIG')
        if 'kind' not in 数据 or not isinstance(数据['kind'],str) or 数据['kind']=='':
            raise 设备身份非法错误('设备身份需要种类','DEVICE_HUB_INVALID_CONFIG')
        if 'secure' not in 数据 or type(数据['secure']) is not bool:
            raise 设备身份非法错误('设备身份需要布尔安全标记','DEVICE_HUB_INVALID_CONFIG')
        浏览器=None
        if 'browser' in 数据 and 数据['browser'] is not None:
            浏览器=设备浏览器.从原始(数据['browser'])
        型号=None
        if 'model' in 数据 and 数据['model'] is not None:
            型号=数据['model']
        平台=None
        if 'platform' in 数据 and 数据['platform'] is not None:
            平台=数据['platform']
        平台版本=None
        if 'platformVersion' in 数据 and 数据['platformVersion'] is not None:
            平台版本=数据['platformVersion']
        return 类(数据['id'],数据['kind'],数据['secure'],型号,平台,平台版本,浏览器)

    def 转字典(自身)->dict:
        '写成线路字典。缺席的展示字段省略'
        结果={'id':自身.标识,'kind':自身.种类,'secure':自身.安全}
        if 自身.型号 is not None:
            结果['model']=自身.型号
        if 自身.平台 is not None:
            结果['platform']=自身.平台
        if 自身.平台版本 is not None:
            结果['platformVersion']=自身.平台版本
        if 自身.浏览器 is not None:
            结果['browser']=自身.浏览器.转字典()
        return 结果

    def 合并(自身,上报:设备身份)->设备身份:
        '把新报的身份合进旧身份。平台换了，属于旧平台的型号与版本就不再保留'
        from .浏览器详情 import 同一平台
        平台=上报.平台 if 上报.平台 is not None else 自身.平台
        浏览器=上报.浏览器 if 上报.浏览器 is not None else 自身.浏览器
        同平台=同一平台(平台,自身.平台)
        型号=上报.型号
        if 型号 is None and 同平台:
            型号=自身.型号
        平台版本=上报.平台版本
        if 平台版本 is None and 同平台:
            平台版本=自身.平台版本
        if 浏览器 is not None and 浏览器.版本 is None and 自身.浏览器 is not None:
            #同名浏览器的新报省略版本时沿用旧版本号
            if 自身.浏览器.名称==浏览器.名称:
                浏览器=设备浏览器(浏览器.名称,自身.浏览器.版本)
        return 设备身份(上报.标识,上报.种类,上报.安全,型号,平台,平台版本,浏览器)


@数据类(frozen=True)
class 设备登录:
    '一次登录带上的身份、登录时刻与上次记下的设备'
    身份:设备身份
    登录毫秒:int|None=None
    上次设备标识:str|None=None

    @classmethod
    def 从原始(类,数据:object)->设备登录:
        '从线路字典读出登录。上次设备标识同时认线路键与本仓旧键'
        if type(数据) is not dict:
            raise 设备身份非法错误('设备登录必须是对象','DEVICE_HUB_INVALID_CONFIG')
        身份=设备身份.从原始(数据)
        登录毫秒=None
        if 'loginAt' in 数据 and 数据['loginAt'] is not None:
            登录毫秒=数据['loginAt']
        上次=None
        if 'lastKnownDeviceId' in 数据 and 数据['lastKnownDeviceId'] is not None:
            上次=数据['lastKnownDeviceId']
        elif '上次设备标识' in 数据 and 数据['上次设备标识'] is not None:
            上次=数据['上次设备标识']
        return 类(身份,登录毫秒,上次)


@数据类(frozen=True)
class 设备属性项:
    '目录行上的一条插件属性。值是已经过无损检查的 JSON'
    键名:str
    值:object


@数据类(frozen=True)
class 设备目录行:
    '所有者看见的一台设备'
    标识:str
    种类:str
    安全:bool
    状态:tuple
    型号:str|None=None
    平台:str|None=None
    平台版本:str|None=None
    浏览器:设备浏览器|None=None
    最近登录毫秒:int|None=None
    属性:tuple=()

    def 转字典(自身)->dict:
        '写成线路字典。空属性表整键不出现'
        结果={
            'id':自身.标识,'kind':自身.种类,'secure':自身.安全,
            'states':[一条.转字典() for 一条 in 自身.状态],
        }
        if 自身.型号 is not None:
            结果['model']=自身.型号
        if 自身.平台 is not None:
            结果['platform']=自身.平台
        if 自身.平台版本 is not None:
            结果['platformVersion']=自身.平台版本
        if 自身.浏览器 is not None:
            结果['browser']=自身.浏览器.转字典()
        if 自身.最近登录毫秒 is not None:
            结果['lastLoginAt']=自身.最近登录毫秒
        if len(自身.属性)>0:
            属性表={}
            for 一项 in 自身.属性:
                属性表[一项.键名]=一项.值
            结果['attributes']=属性表
        return 结果


@数据类(frozen=True)
class 设备列表:
    '所有者可见的整份目录'
    主机标识:str
    当前设备标识:str|None
    设备:tuple
    轮询毫秒:int

    def 转字典(自身)->dict:
        '写成线路字典'
        return {
            'hostId':自身.主机标识,
            'currentDeviceId':自身.当前设备标识,
            'devices':[一行.转字典() for 一行 in 自身.设备],
            'pollIntervalMs':自身.轮询毫秒,
        }


@数据类(frozen=True)
class 设备中心配置:
    '校验后的目录容量与轮询间隔'
    认浏览器配置:bool
    最大设备数:int
    轮询毫秒:int


@数据类(frozen=True)
class 用户代理描述:
    '只从 User-Agent 读出的设备描述'
    浏览器名:str|None=None
    浏览器版本:str|None=None
    平台:str|None=None
    系统版本:str|None=None
    系统构建:str|None=None
    形态:str|None=None
    型号:str|None=None

    def 转字典(自身)->dict:
        '写成界面与请求解析共用的字段。缺席的键不出现'
        结果={}
        if 自身.浏览器名 is not None:
            结果['browserName']=自身.浏览器名
        if 自身.浏览器版本 is not None:
            结果['browserVersion']=自身.浏览器版本
        if 自身.平台 is not None:
            结果['platform']=自身.平台
        if 自身.系统版本 is not None:
            结果['osVersion']=自身.系统版本
        if 自身.系统构建 is not None:
            结果['osBuild']=自身.系统构建
        if 自身.形态 is not None:
            结果['formFactor']=自身.形态
        if 自身.型号 is not None:
            结果['model']=自身.型号
        return 结果


@数据类(frozen=True)
class 浏览器品牌:
    '客户端提示里的一条品牌与版本'
    品牌:str
    版本:str


@数据类(frozen=True)
class 浏览器描述:
    '由请求头读出的设备描述。原文 UA 与凭据都不进结果'
    平台:str|None=None
    型号:str|None=None
    平台版本:str|None=None
    系统版本:str|None=None
    系统构建:str|None=None
    形态:str|None=None
    浏览器名:str|None=None
    浏览器版本:str|None=None
    移动:bool|None=None
    品牌:tuple=()
    全版本:tuple=()
    有浏览器用户代理:bool=False


@数据类(frozen=True)
class 浏览器详情:
    '页面上报并校验过的展示字段'
    平台:str|None=None
    平台版本:str|None=None
    型号:str|None=None
    浏览器:设备浏览器|None=None
    桌面模式平板:bool=False

    @classmethod
    def 从原始(类,数据:object)->浏览器详情:
        '从页面上报字典读出详情。校验失败由调用方先走读上报'
        if type(数据) is not dict:
            raise 设备身份非法错误('浏览器详情必须是对象','DEVICE_HUB_INVALID_CONFIG')
        浏览器=None
        if 'browser' in 数据 and 数据['browser'] is not None:
            浏览器=设备浏览器.从原始(数据['browser'])
        平板=False
        if 'desktopModeIPad' in 数据 and 数据['desktopModeIPad'] is True:
            平板=True
        平台=None
        if 'platform' in 数据 and 数据['platform'] is not None:
            平台=数据['platform']
        平台版本=None
        if 'platformVersion' in 数据 and 数据['platformVersion'] is not None:
            平台版本=数据['platformVersion']
        型号=None
        if 'model' in 数据 and 数据['model'] is not None:
            型号=数据['model']
        return 类(平台,平台版本,型号,浏览器,平板)

    def 转字典(自身)->dict:
        '写成页面上报字典。未给出的字段省略'
        结果={}
        if 自身.平台 is not None:
            结果['platform']=自身.平台
        if 自身.平台版本 is not None:
            结果['platformVersion']=自身.平台版本
        if 自身.型号 is not None:
            结果['model']=自身.型号
        if 自身.浏览器 is not None:
            结果['browser']=自身.浏览器.转字典()
        if 自身.桌面模式平板 is True:
            结果['desktopModeIPad']=True
        return 结果


@数据类(frozen=True)
class 对等主体:
    '准入结果里的主体。种类缺席表示按所有者处理'
    种类:str|None=None

    @classmethod
    def 从原始(类,数据:object)->对等主体|None:
        '从主体字典读出种类'
        if 数据 is None:
            return None
        if type(数据) is not dict:
            raise 设备身份非法错误('对等主体必须是对象','DEVICE_HUB_INVALID_CONFIG')
        种类=None
        if 'kind' in 数据:
            种类=数据['kind']
        return 类(种类)


@数据类(frozen=True)
class 在线帧:
    '在线流交给调用方的一帧'
    主机标识:str
    识别来源:str|None


@数据类(frozen=True)
class 识别登记柄:
    '识别来源登记后交回的句柄'
    认领:object
    拆除:object


@数据类(frozen=True)
class 属性登记柄:
    '一条目录属性登记后交回的写入柄'
    设值:object
    删值:object
    拆除:object


class 登出提供方:
    '一个签发方如何认设备、吊销凭据并接收失败报告'
    def __init__(自身,模式:str,拥有设备:可调用,吊销设备:可调用,登出失败:可调用):
        '模式只有 none 与 revoke'
        自身.模式=模式
        自身.拥有设备=拥有设备
        自身.吊销设备=吊销设备
        自身.登出失败=登出失败

    @classmethod
    def 从原始(类,数据:object)->登出提供方:
        '从提供方字典读出四个槽'
        if type(数据) is not dict:
            raise 设备身份非法错误('登出提供方必须是对象','DEVICE_HUB_INVALID_CONFIG')
        if 'mode' not in 数据:
            raise 设备身份非法错误('登出提供方需要模式','DEVICE_HUB_INVALID_CONFIG')
        return 类(数据['mode'],数据['ownsDevice'],数据['revokeDevice'],数据['onLogoutFailed'])


@数据类(frozen=True)
class 吊销结局:
    '签发方吊销后交回的状态与可选公开详情'
    状态:str
    详情:object=None


@数据类(frozen=True)
class 登出失败报告:
    '交给签发方的失败说明'
    设备标识:str
    签发方:str
    错误码:str


@数据类(frozen=True)
class 登出签发结果:
    '一个签发方在本次登出里的结论'
    签发方:str
    状态:str
    详情:object=None

    def 转字典(自身)->dict:
        '写成线路字典。没有详情时省略该键'
        结果={'issuer':自身.签发方,'state':自身.状态}
        if 自身.详情 is not None:
            结果['details']=自身.详情
        return 结果


@数据类(frozen=True)
class 登出结果:
    '一次设备登出的总结局'
    状态:str
    设备标识:str|None=None
    原因:str|None=None
    签发结果:tuple=()

    def 转字典(自身)->dict:
        '写成线路字典'
        if 自身.状态=='rejected':
            return {'status':'rejected','reason':自身.原因}
        return {
            'status':自身.状态,
            'deviceId':自身.设备标识,
            'issuers':[一项.转字典() for 一项 in 自身.签发结果],
        }


@数据类(frozen=True)
class 目录快照事件:
    '生命周期观察开始时的目录与绑定'
    种类:str
    设备:tuple
    绑定:tuple


@数据类(frozen=True)
class 设备加入事件:
    '目录里新出现一行'
    种类:str
    设备:设备目录行


@数据类(frozen=True)
class 设备绑定事件:
    '一条连接绑到一台设备'
    种类:str
    设备标识:str
    对等标识:str


@数据类(frozen=True)
class 设备解绑事件:
    '一条连接离开一台设备'
    种类:str
    设备标识:str
    对等标识:str


@数据类(frozen=True)
class 设备识别事件:
    '一条登录被认到另一台设备'
    种类:str
    先前标识:str
    设备标识:str
    对等标识:str


@数据类(frozen=True)
class 设备移除事件:
    '目录里去掉一行'
    种类:str
    设备标识:str


@数据类(frozen=True)
class 设备观察快照:
    '单台设备观察开始时的投影。设备不在时为空'
    种类:str
    设备:设备目录行|None


@数据类(frozen=True)
class 设备观察更新:
    '一台设备的投影变了'
    种类:str
    设备:设备目录行


@数据类(frozen=True)
class 设备观察移除:
    '一台设备从观察里消失'
    种类:str
    设备标识:str


@数据类(frozen=True)
class 目录观察快照:
    '整份目录观察开始时的全部行'
    种类:str
    设备:tuple


@数据类(frozen=True)
class 对等绑定记录:
    '生命周期快照里的一条连接与设备对应'
    对等标识:str
    设备标识:str
