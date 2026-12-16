import re
from ...依赖.cordis import 服务
from . import (
    json值,
    主体,
    拥有值,
    异常,
    远程信息,
    远程制品,
    远程访问,
)
from .json值 import 是否远程json值,是否远程上行项
from .主体 import 主体于
from .拥有值 import 协议拥有值标记,协议拥有值,是否协议拥有值,构造协议拥有值
from .异常 import 远程错误,查找策略失败,协议消息错误
from .远程信息 import 创建远程信息,是否远程方法
from .远程制品 import 透传模式,严格编解码,调用描述符,远程贡献,取远程错误
from .远程访问 import 是全局资源,资源于

__all__=[
    '是否合法远程段','查找策略失败','协议消息错误',
    '绑定远程网关','远程服务','远程','远程作用域','远程方法列表',
    '透传模式','严格编解码','调用描述符','远程贡献','远程错误','取远程错误',
    '协议拥有值标记','协议拥有值','是否协议拥有值','构造协议拥有值',
    '是否远程json值','是否远程上行项',
    '主体于',
    '创建远程信息','是否远程方法',
    '是全局资源','资源于',
    'json值','主体','拥有值','异常','远程信息','远程制品','远程访问',
]

远程段模式=re.compile(r'^[A-Za-z0-9_$.-]+\Z',re.ASCII)
远程标记属性='_typert_remote_marker'
直接选项键=frozenset(('name','mode','resources'))
作用域选项键=frozenset(('name','resources'))

def 是否合法远程段(值):
    '端点段能否原样放进共享 RPC 载体。单独的 `.` 与 `..` 排除'
    return 值!='.' and 值!='..' and 远程段模式.match(值) is not None

def 校验段名(主语,值):
    '非法端点段则抛。主语只出现在给人看的说明里'
    if not isinstance(值,str) or not 是否合法远程段(值):
        raise 协议消息错误(f'{主语}只能包含端点段字符')

def 读取调用(_目标,_错误):
    '调用外读 invocation 得到空；进行中由上下文自己的字段盖住'
    return None

def 提供调用访问器(上下文):
    '同一棵上下文树只在根上登记一次 invocation 访问器'
    根=上下文.根
    if 'invocation' in 根.反射.属性表:
        return
    根.定义访问器('invocation',读取调用)

def 调用标记相同(左,右):
    '直接调用只比 kind。Context 调用还要比作用域键'
    if 左.get('kind')=='direct':
        return 右.get('kind')=='direct'
    if 右.get('kind')=='direct':
        return False
    return 左.get('context')==右.get('context')

def 资源读取器(资源表):
    '装饰时收齐种类到读取函数。空表或非函数当场拒绝'
    if not isinstance(资源表,dict) or len(资源表)==0:
        raise 协议消息错误('远程资源至少要有一个读取器')
    读取器={}
    for 种类,读取 in 资源表.items():
        if not isinstance(种类,str) or not callable(读取):
            raise 协议消息错误(f'远程资源 "{种类}" 的读取器必须是函数')
        读取器[种类]=读取
    return 读取器

def 标记选项(选项,接受的键,说明):
    '从装饰器选项里取出导出名、流模式和资源读取器'
    if len(选项)==0 or any(键 not in 接受的键 for 键 in 选项):
        raise 协议消息错误(说明)
    if 'mode' in 选项 and 选项['mode']!='stream':
        raise 协议消息错误(说明)
    结果={}
    if 'name' in 选项 and 选项['name'] is not None:
        校验段名('远程导出名',选项['name'])
        结果['导出名']=选项['name']
    if 选项.get('mode')=='stream':
        结果['模式']='stream'
    if 'resources' in 选项 and 选项['resources'] is not None:
        结果['资源']=资源读取器(选项['resources'])
    return 结果

def 记下标记到函数(方法,调用模式,导出名=None,模式=None,资源=None):
    '类体执行时实例还不存在，标记先挂在函数上，读取时再按方法解析顺序收集'
    标记={'invocation':dict(调用模式)}
    if 导出名 is not None and 导出名!=方法.__name__:
        标记['exportName']=导出名
    if 模式 is not None:
        标记['mode']=模式
    if 资源 is not None:
        标记['resources']=资源
    现有标记=getattr(方法,远程标记属性,None)
    if 现有标记 is not None:
        导出相同=现有标记.get('exportName')==标记.get('exportName')
        模式相同=现有标记.get('mode')==标记.get('mode')
        资源相同=现有标记.get('resources')==标记.get('resources')
        if 导出相同 and 模式相同 and 资源相同 and 调用标记相同(现有标记['invocation'],标记['invocation']):
            return
        raise 协议消息错误(f'远程方法 "{方法.__name__}" 的调用标记冲突')
    setattr(方法,远程标记属性,标记)

def 套上标记(方法,调用模式,选项):
    '把一份拆开选项开的标记写到方法上'
    记下标记到函数(方法,调用模式,选项.get('导出名'),选项.get('模式'),选项.get('资源'))
    return 方法

def 直接装饰器(选项):
    '返回把直接调用标记写到方法上的装饰器'
    def 装饰器(方法):
        return 套上标记(方法,{'kind':'direct'},选项)
    return 装饰器

def 绑定远程网关(服务实例,服务键,选项=None):
    '把可见服务字段绑到 Cordis 键与线路命名空间。命名空间缺省等于服务键，空串不算缺省'
    if 选项 is None:
        选项={}
    校验段名('服务键',服务键)
    if 'namespace' in 选项 and 选项['namespace'] is not None:
        命名空间=选项['namespace']
    else:
        命名空间=服务键
    校验段名('命名空间',命名空间)
    上下文=服务实例.所属上下文
    if 上下文 is not None:
        提供调用访问器(上下文)
    return {'service':服务实例,'serviceKey':服务键,'namespace':命名空间}

class 远程服务(服务):
    '经网关暴露注册名。typertRemote 供网关按名读取'
    def __init__(自身,上下文,服务键,选项=None):
        '先以服务键登记，再用登记后的名称做网关绑定'
        super().__init__(上下文,服务键)
        if 选项 is None:
            选项={}
        自身.typertRemote=绑定远程网关(自身,自身.名称,选项)

def 远程(方法或选项=None):
    '把公开实例方法标成直接远程调用。无参、字符串导出名，或 name、mode、resources 选项'
    if callable(方法或选项):
        return 直接装饰器({})(方法或选项)
    if isinstance(方法或选项,dict):
        选项=标记选项(方法或选项,直接选项键,'直接远程选项只能包含 name、mode 为 stream、resources')
        return 直接装饰器(选项)
    if 方法或选项 is not None:
        校验段名('远程导出名',方法或选项)
        return 直接装饰器({'导出名':方法或选项})
    return 直接装饰器({})

def 远程作用域(键,选项=None):
    '为从某一个远程作用域解析的方法创建装饰器。第二参可以是导出名或 name、resources 选项'
    校验段名('作用域键',键)
    调用模式={'kind':'context','context':键}
    if isinstance(选项,dict):
        拆开选项=标记选项(选项,作用域选项键,'作用域远程选项只能包含 name 或 resources')
    elif isinstance(选项,str):
        校验段名('远程导出名',选项)
        拆开选项={'导出名':选项}
    elif 选项 is not None:
        raise 协议消息错误('作用域远程的第二参只能是导出名或选项')
    else:
        拆开选项={}
    def 装饰器(方法):
        return 套上标记(方法,调用模式,拆开选项)
    return 装饰器

def 远程方法列表(服务实例):
    '读取活实例上的远程标记。子类同名方法遮住基类，即使子类自己没有标记'
    结果=[]
    见过的名字=set()
    for 类 in type(服务实例).__mro__:
        for 名,成员 in 类.__dict__.items():
            if 名 in 见过的名字 or not callable(成员):
                continue
            见过的名字.add(名)
            标记=getattr(成员,远程标记属性,None)
            if 标记 is None:
                continue
            项={'method':名,'invocation':dict(标记['invocation'])}
            if 'exportName' in 标记:
                项['exportName']=标记['exportName']
            if 'mode' in 标记:
                项['mode']=标记['mode']
            if 'resources' in 标记:
                项['resources']=标记['resources']
            结果.append(项)
    return 结果
