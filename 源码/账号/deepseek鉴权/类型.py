'请求鉴权的值对象：部署连接、请求目的地、请求、候选与授权。线协议驼峰键只出现在各自的转换方法里'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import urlparse as 解析网址
lazy from ...工具.值 import 解析数据类,字段,任意json
lazy from .异常 import 鉴权请求非法

__all__=[
    '鉴权种类','计费方式','密钥请求头',
    '网址工具','部署连接','请求目的地','路径目的地','绝对地址目的地',
    '覆盖项','连接覆盖','请求头项','鉴权请求',
    '种类连接','未解析候选','鉴权候选','签发授权',
]

鉴权种类=('api-key','account')
计费方式=('auto','api-key','account')
密钥请求头=('authorization','x-api-key')

class 网址工具:
    '鉴权只用到网址的源点与用户信息比较'
    默认端口={'http':80,'https':443}

    @staticmethod
    def 源点(网址:str)->str:
        '协议加主机与端口，用户信息与路径不参与比较。不是绝对网址时抛 ValueError，与 JS 的 URL 构造器一致'
        解析=解析网址(网址)
        主机=解析.hostname
        if len(解析.scheme)==0 or 主机 is None:
            raise ValueError('网址必须带协议与主机')
        if ':' in 主机:
            主机='['+主机+']'#urlparse 去掉了 IPv6 的方括号，源点要原样带上
        端口=解析.port
        if 端口 is None or 端口==网址工具.默认端口.get(解析.scheme):
            return f'{解析.scheme}://{主机}'
        return f'{解析.scheme}://{主机}:{端口}'

    @staticmethod
    def 含用户信息(网址:str)->bool:
        '网址是否带用户名或密码。带凭证的地址不能当作部署地址'
        解析=解析网址(网址)
        有用户=解析.username is not None and 解析.username!=''
        有密码=解析.password is not None and 解析.password!=''
        return 有用户 or 有密码

@解析数据类(错误=鉴权请求非法)
class 部署连接:
    '一种凭据所属的部署，以及密钥在该部署下从哪条引用读、诊断里挂谁的名字'
    基址:str=字段(键名='baseURL')
    引用:str|None=字段(键名='reference',默认值=None)
    所有者:str|None=字段(键名='owner',默认值=None)

    def 源点(自身)->str:
        '基址的源点，端点必须落在它之下。基址不是网址时抛 ValueError'
        return 网址工具.源点(自身.基址)

    @classmethod
    def 校验启动环境地址(类,配置值:str,变量名:str)->部署连接:
        '启动环境给的部署地址必须是不含凭证的 HTTP(S) URL，否则抛 ValueError'
        解析=解析网址(配置值)
        if 解析.scheme not in ('http','https') or 网址工具.含用户信息(配置值):
            raise ValueError(f'{变量名} 必须是不含凭证的 HTTP(S) URL')
        return 类(配置值)

@解析数据类(错误=鉴权请求非法)
class 请求目的地:
    '请求要去的地方：部署源点之下的一条路径，或一个绝对地址'

    @classmethod
    def 从原始(类,原始:object)->请求目的地:
        '只按出现了哪个键判别形态；两个键都在时按路径处理'
        if not isinstance(原始,dict):
            raise 鉴权请求非法('deepseek鉴权：destination 必须是对象')
        if 'path' in 原始:
            路径=原始['path']
            if not isinstance(路径,str):
                raise 鉴权请求非法('deepseek鉴权：destination.path 必须是字符串')
            return 路径目的地.解析({'path':路径})
        地址=原始['url'] if 'url' in 原始 else None
        if not isinstance(地址,str):
            raise 鉴权请求非法('deepseek鉴权：destination 必须给出 path 或 url 字符串')
        return 绝对地址目的地.解析({'url':地址})

    def 端点于(自身,源点:str)->str|None:
        '路径接到源点后面；绝对地址只有落在源点下且不带凭证时才交回原地址'
        match 自身:
            case 路径目的地():
                return 源点+自身.路径
            case 绝对地址目的地():
                if 网址工具.源点(自身.地址)!=源点:
                    return None
                if 网址工具.含用户信息(自身.地址):
                    return None
                return 自身.地址
            case _:
                raise 鉴权请求非法(f'deepseek鉴权：不认识的目的地形态 {type(自身).__name__}')

@解析数据类(错误=鉴权请求非法)
class 路径目的地(请求目的地):
    '部署源点之下的一条路径'
    路径:str=字段(键名='path')

@解析数据类(错误=鉴权请求非法)
class 绝对地址目的地(请求目的地):
    '一个绝对地址；只有落在部署源点之下且不带凭证时才由该种类服务'
    地址:str=字段(键名='url')

请求目的地.解析=classmethod(请求目的地.__dict__['从原始'].__func__)

@数据类(frozen=True)
class 覆盖项:
    '调用方自带的一种连接。入口就解析成部署连接，形状不对的那一次失败留到这一种被计费时才报'
    种类:str
    连接:部署连接|None=None
    失败:Exception|None=None

    @classmethod
    def 从原始(类,种类:str,原始:object)->覆盖项:
        '解析一次；坏连接不在请求入口拦，否则别的种类也会跟着失败'
        try:
            return 类(种类,部署连接.解析(原始))
        except 鉴权请求非法 as 错误:
            return 类(种类,失败=错误)

    def 取(自身)->部署连接|None:
        '解析好的连接；当初解析失败就抛回那次失败'
        if 自身.失败 is not None:
            raise 自身.失败
        return 自身.连接

@解析数据类(错误=鉴权请求非法)
class 连接覆盖:
    '调用方为某些种类自带的连接，用来顶替已挂连接与默认部署'
    表项:tuple=字段(键名='items')

    @classmethod
    def 从原始(类,原始:object)->连接覆盖:
        '只收非空的连接；null 与缺席同义，交给下一层'
        if not isinstance(原始,dict):
            raise 鉴权请求非法('deepseek鉴权：connections 必须是按种类索引的对象')
        表项=[]
        for 种类,连接 in 原始.items():
            if 连接 is None:
                continue
            表项.append(覆盖项.从原始(种类,连接))
        return 类(tuple(表项))

    def 取(自身,种类:str)->部署连接|None:
        '这一种自带的连接；没有则为空。坏连接在这里抛出，由候选阶段收成未解析项'
        for 项 in 自身.表项:
            if 项.种类==种类:
                return 项.取()
        return None

连接覆盖.解析=classmethod(连接覆盖.__dict__['从原始'].__func__)

@解析数据类(错误=鉴权请求非法)
class 请求头项:
    '一条可直接发送的请求头'
    名称:str=字段(键名='name')
    值:str=字段(键名='value')

    @staticmethod
    def 成表(头表:dict)->tuple:
        '把账号服务交来的头字典收成只读表项'
        return tuple(请求头项(名称,值) for 名称,值 in 头表.items())

@解析数据类(错误=鉴权请求非法)
class 鉴权请求:
    '一次需要鉴权的请求。种类顺序由计费决定，目的地绑到各自部署的源点'
    消费者:str=字段(键名='consumer',最小长度=1)
    接受种类:tuple[str,...]=字段(键名='accepts')
    目的地:请求目的地=字段(键名='destination')
    计费:str|None=字段(键名='billing',默认值=None)
    路由:str|None=字段(键名='route',默认值=None)
    自带连接:连接覆盖|None=字段(键名='connections',默认值=None)
    密钥头名:tuple[str,...]=字段(键名='apiKeyHeaders',默认值=('authorization',))

    @classmethod
    def 从字典(类,请求:object)->鉴权请求:
        '本包唯一的请求入口：调用方交来的字典在这里校验并构造一次'
        if not isinstance(请求,dict):
            raise 鉴权请求非法('deepseek鉴权：请求必须是对象')
        消费者=请求['consumer'] if 'consumer' in 请求 else None
        if not isinstance(消费者,str) or len(消费者)==0:
            raise 鉴权请求非法('deepseek鉴权：consumer 必须是非空字符串')
        接受=请求['accepts'] if 'accepts' in 请求 else None
        if not isinstance(接受,(list,tuple)):
            raise 鉴权请求非法('deepseek鉴权：accepts 必须是种类列表')
        计费=请求['billing'] if 'billing' in 请求 and 请求['billing'] is not None else None
        路由=请求['route'] if 'route' in 请求 and 请求['route'] is not None else None
        头名=请求['apiKeyHeaders'] if 'apiKeyHeaders' in 请求 and 请求['apiKeyHeaders'] is not None else ('authorization',)
        原始目的地=请求['destination'] if 'destination' in 请求 else None
        原始连接=请求['connections'] if 'connections' in 请求 and 请求['connections'] is not None else None
        return 类(
            消费者,
            tuple(接受),
            请求目的地.从原始(原始目的地),
            计费,
            路由,
            None if 原始连接 is None else 连接覆盖.从原始(原始连接),
            tuple(头名),
        )

    def 接受(自身,种类:str)->bool:
        '目的地 API 是否接受这一种凭据'
        return 种类 in 自身.接受种类

    def 计费顺序(自身,路由种类:str|None)->tuple:
        '计费先试的种类顺序。auto 跟随会话模型路由，没有连接的路由先试 API 密钥'
        if 自身.计费 is not None and 自身.计费!='auto':
            return (自身.计费,)
        if 路由种类=='account':
            return ('account','api-key')
        if 路由种类=='api-key':
            return ('api-key',)
        return ('api-key','account')

@数据类(frozen=True)
class 种类连接:
    '一种类已经挂上的路由和连接读取。只在本服务里用'
    路由:object
    连接读取:object

@解析数据类(错误=鉴权请求非法)
class 未解析候选:
    '连接或部署读失败。交给调用方时再组回原键'
    种类:str=字段(键名='kind')
    未解析:str=字段(键名='unresolved')
    错误:任意json=字段(键名='error')

@解析数据类(错误=鉴权请求非法)
class 鉴权候选:
    '一种类的可解析候选。已配置与解析都是回调，凭证要等调用时才读'
    种类:str=字段(键名='kind')
    端点:str=字段(键名='endpoint')
    已配置:任意json=字段(键名='configured')
    解析:任意json=字段(键名='resolve')
    引用:str|None=字段(键名='reference',默认值=None)

@数据类(frozen=True)
class 签发授权:
    '已经签发的请求凭证。引用只在 api-key 上出现，拒绝回调只在账号种类上出现'
    种类:str
    端点:str
    头表:tuple
    引用:str|None=None
    拒绝:object=None

    def 成字典(自身)->dict:
        '调用方按 kind、endpoint、headers 读；api-key 另有 reference，账号可有 reject'
        结果={'kind':自身.种类,'endpoint':自身.端点}
        if 自身.引用 is not None:
            结果['reference']=自身.引用
        结果['headers']={项.名称:项.值 for 项 in 自身.头表}
        if 自身.拒绝 is not None:
            结果['reject']=自身.拒绝
        return 结果
