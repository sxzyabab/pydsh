'连接器的记录与协议：机器人记录、机器人准入、平台登记与运行状态。外部字典只在入口与出口各转换一次'
from __future__ import annotations
lazy from typing import Any
lazy from pydantic import BaseModel,ConfigDict,Field,ValidationError
lazy from ...工具.值 import 解析数据类,字段,任意json
lazy from .异常 import 即时通讯连接器配置错误
lazy from .键 import 连接器键工具

__all__=[
    '域名称','域版本','机器人记录模式',
    '机器人准入','机器人补丁','机器人记录','机器人创建请求','扫码开通请求','平台登记',
    '机器人运行状态','已停止','平台未开启','与其他插件冲突','启动中','运行中','运行失败',
]

域名称='im_connector'
域版本=1

################################ 存储模式 ################################

class 访问记录(BaseModel):
    '一个机器人的访问控制'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    聊天表:tuple[str,...]=Field(alias='chats',description='允许的聊天')
    用户表:tuple[str,...]=Field(alias='users',description='允许的用户')
    可写:bool=Field(alias='writable',description='是否接受写入')
    派发:Any=Field(None,alias='dispatch',description='派发策略')


class 机器人记录模式(BaseModel):
    'im_connector 域里的一条机器人记录。密钥是凭据记录，从不放这里'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    标识:str=Field(alias='id',description='机器人标识')
    平台:str=Field(alias='platform',description='平台标识')
    标签:str=Field(alias='label',description='展示名')
    应用标识:str=Field(alias='appId',description='平台侧应用标识')
    撒托里标识:str=Field(alias='satoriId',description='适配器侧的机器人标识')
    选项表:dict[str,Any]=Field(alias='options',description='平台自己的选项载荷')
    拥有者:str|None=Field(None,alias='owner',description='绑定它的用户')
    已启用:bool=Field(alias='enabled',description='是否启用')
    访问:访问记录=Field(alias='access',description='访问控制')
    创建时刻:float=Field(alias='createdAt',description='创建时刻的纪元毫秒')
    更新时刻:float=Field(alias='updatedAt',description='更新时刻的纪元毫秒')
################################ 准入 ################################

@解析数据类(错误=即时通讯连接器配置错误)
class 机器人准入:
    '一条机器人的准入：放行的会话与用户、是否可写，以及回复智能体派发'
    会话表:tuple[str,...]=字段(键名='chats')
    用户表:tuple[str,...]=字段(键名='users')
    可写:bool=字段(键名='writable')
    派发:任意json|None=字段(键名='dispatch')#宿主的派发协议载荷，本包只原样转交

    @classmethod
    def 从记录(类,记录:dict)->机器人准入:
        '把界面交来或已存的准入字典收成只读值；列表必须是字符串表，派发原样保留'
        if not isinstance(记录,dict):
            raise 即时通讯连接器配置错误('机器人准入必须是对象')
        return 类.解析({
            'chats':记录['chats'] if 'chats' in 记录 else None,
            'users':记录['users'] if 'users' in 记录 else None,
            'writable':记录['writable'] if 'writable' in 记录 else None,
            'dispatch':记录['dispatch'] if 'dispatch' in 记录 else None,
        })

    def 生成准入规则(自身,机器人标识:str,撒托里标识:str)->dict:
        '生成交给即时通讯宿主的准入规则；没有派发时不写 dispatch 键'
        规则={
            'id':连接器键工具.生成准入规则标识(机器人标识),
            'bot':撒托里标识,
            'chats':list(自身.会话表),
            'users':list(自身.用户表),
            'writable':自身.可写,
        }
        if 自身.派发 is not None:
            规则['dispatch']=自身.派发
        return 规则

    def 放行用户(自身,用户标识:str)->机器人准入:
        '把一名用户加进放行名单；已在名单里就原样交回'
        if 用户标识 in 自身.用户表:
            return 自身
        return 机器人准入(自身.会话表,自身.用户表+(用户标识,),自身.可写,自身.派发)

################################ 机器人记录 ################################

@解析数据类(错误=即时通讯连接器配置错误)
class 机器人记录:
    '一条已存机器人。密钥是凭据记录，从不在这份值里'
    标识:str=字段(键名='id')
    平台:str=字段(键名='platform')
    名称:str=字段(键名='label')
    应用标识:str=字段(键名='appId')
    撒托里标识:str=字段(键名='satoriId')
    选项:任意json=字段(键名='options')#平台自己的选项载荷，按平台的选项模式解析，本包原样保存
    创建者:str|None=字段(键名='owner')
    启用:bool=字段(键名='enabled')
    准入:机器人准入=字段(键名='access')
    创建时刻:int=字段(键名='createdAt')
    更新时刻:int=字段(键名='updatedAt')

    @classmethod
    def 从记录(类,记录:dict)->机器人记录:
        '把已存的机器人记录字典收成只读值。选项复制一份，与存储里那份不再共享'
        return 类.解析({
            'id':记录['id'],
            'platform':记录['platform'],
            'label':记录['label'],
            'appId':记录['appId'],
            'satoriId':记录['satoriId'],
            'options':dict(记录['options']),
            'owner':记录['owner'],
            'enabled':记录['enabled'],
            'access':机器人准入.从记录(记录['access']).转字典(),
            'createdAt':记录['createdAt'],
            'updatedAt':记录['updatedAt'],
        })

    def 转记录(自身)->dict:
        '写回存储、界面与平台插件用的驼峰字典。选项复制一份，调用方改不到记录里那一份'
        结果=自身.转字典()
        结果['options']=dict(自身.选项)
        return 结果

    def 替换(自身,补丁:机器人补丁,更新时刻:int)->机器人记录:
        '按补丁换字段；补丁没给出的项保持原值'
        return 机器人记录(
            自身.标识,
            自身.平台,
            自身.名称 if 补丁.名称 is None else 补丁.名称,
            自身.应用标识,
            自身.撒托里标识,
            dict(自身.选项) if 补丁.选项 is None else dict(补丁.选项),
            自身.创建者,
            自身.启用 if 补丁.启用 is None else 补丁.启用,
            自身.准入 if 补丁.准入 is None else 补丁.准入,
            自身.创建时刻,
            更新时刻,
        )

@解析数据类(错误=即时通讯连接器配置错误)
class 机器人补丁:
    '更新一条机器人的补丁；None 表示不改这一项'
    名称:str|None=字段(键名='label',默认值=None)
    选项:任意json|None=字段(键名='options',默认值=None)
    启用:bool|None=字段(键名='enabled',默认值=None)
    准入:机器人准入|None=字段(键名='access',默认值=None)

    @classmethod
    def 从记录(类,记录:dict)->机器人补丁:
        '把界面交来的补丁字典收成只读值；缺席的键不改这一项'
        准入=None
        if 'access' in 记录 and 记录['access'] is not None:
            准入=机器人准入.从记录(记录['access']).转字典()
        return 类.解析({
            'label':记录['label'] if 'label' in 记录 else None,
            'options':记录['options'] if 'options' in 记录 else None,
            'enabled':记录['enabled'] if 'enabled' in 记录 else None,
            'access':准入,
        })

################################ 创建请求 ################################

@解析数据类(错误=即时通讯连接器配置错误)
class 机器人创建请求:
    '存一条机器人需要的全部输入：身份、密钥与准入。密钥只在这条请求上出现一次'
    平台:str=字段(键名='platform')
    名称:str=字段(键名='label')
    应用标识:str=字段(键名='appId')
    密钥:str=字段(键名='secret')
    选项:任意json=字段(键名='options')#平台选项载荷，存入前按平台选项模式解析
    准入:机器人准入=字段(键名='access')
    创建者:str|None=字段(键名='owner',默认值=None)
    启用:bool|None=字段(键名='enabled',默认值=None)

    @classmethod
    def 从记录(类,记录:dict)->机器人创建请求:
        '把界面或平台插件交来的创建字典收成只读值；启用缺席表示按默认启用'
        选项=记录['options'] if 'options' in 记录 else None
        准入=机器人准入.从记录(记录['access']).转字典()
        return 类.解析({
            'platform':记录['platform'],
            'label':记录['label'],
            'appId':记录['appId'],
            'secret':记录['secret'],
            'options':{} if 选项 is None else dict(选项),
            'access':准入,
            'owner':记录['owner'] if 'owner' in 记录 else None,
            'enabled':记录['enabled'] if 'enabled' in 记录 else None,
        })

################################ 扫码开通 ################################

@解析数据类(错误=即时通讯连接器配置错误)
class 扫码开通请求:
    '界面发起扫码开通时交给连接器的请求。交互面是回调表，不随值对象走'
    平台:str=字段(键名='platform')
    名称:str=字段(键名='label')
    选项:任意json=字段(键名='options')#平台选项载荷，交给平台选项模式解析
    准入:机器人准入=字段(键名='access')
    启用:bool|None=字段(键名='enabled',默认值=None)
    加入创建者:bool=字段(键名='admitOwner',默认值=False)

    @classmethod
    def 从记录(类,记录:dict)->扫码开通请求:
        '把界面交来的开通请求字典收成只读值；admitOwner 缺席表示不放行创建者'
        选项=记录['options'] if 'options' in 记录 else None
        加入创建者='admitOwner' in 记录 and 记录['admitOwner'] is True
        return 类.解析({
            'platform':记录['platform'],
            'label':记录['label'],
            'options':{} if 选项 is None else dict(选项),
            'access':机器人准入.从记录(记录['access']).转字典(),
            'enabled':记录['enabled'] if 'enabled' in 记录 else None,
            'admitOwner':加入创建者,
        })

################################ 平台登记 ################################

class 平台登记:
    '一个平台插件交给连接器的登记：选项模式、适配器插件与三组可选回调'
    def __init__(自身,标识:str,选项模式:object,适配器:object,撒托里标识:object,适配器配置:object,开通:object=None,检查:object=None,用户头像:object=None):
        '照登记字典的字段存下；缺席的回调就是平台不做这件事'
        自身.标识=标识
        自身.选项模式=选项模式
        自身.适配器=适配器
        自身.撒托里标识=撒托里标识
        自身.适配器配置=适配器配置
        自身.开通=开通
        自身.检查=检查
        自身.用户头像=用户头像

    @classmethod
    def 从记录(类,记录:dict)->平台登记:
        '把平台插件交来的登记字典收成对象；标识、选项模式与两组必需回调缺一不可'
        标识=记录['id']
        if not isinstance(标识,str) or len(标识.strip())==0:
            raise 即时通讯连接器配置错误('平台登记的 id 不能为空')
        选项模式=记录['options']
        撒托里标识=记录['satoriId']
        适配器配置=记录['adapterConfig']
        是选项模式=hasattr(选项模式,'校验数据')
        if not 是选项模式 or not callable(撒托里标识) or not callable(适配器配置):
            raise 即时通讯连接器配置错误(
                f'平台 {标识} 的登记缺少 options、satoriId 或 adapterConfig')
        return 类(
            标识,
            选项模式,
            记录['adapter'],
            撒托里标识,
            适配器配置,
            记录['provision'] if 'provision' in 记录 else None,
            记录['check'] if 'check' in 记录 else None,
            记录['userAvatar'] if 'userAvatar' in 记录 else None,
        )

    def 校验选项(自身,选项:dict)->object:
        '用平台的选项模式解析机器人选项；模式拒绝时换成连接器错误'
        try:
            return 自身.选项模式.校验数据(选项)
        except (ValidationError,ValueError) as 错误:
            raise 即时通讯连接器配置错误(
                f'即时通讯连接器平台 {自身.标识} 的选项不合法：{错误}') from None

    def 能开通(自身)->bool:
        '这个平台能在开通对话里创建应用'
        return 自身.开通 is not None

    def 能检查(自身)->bool:
        '这个平台能检查应用是否已经配好'
        return 自身.检查 is not None

    def 能提供头像(自身)->bool:
        '这个平台能给出用户在该应用眼里的头像'
        return 自身.用户头像 is not None

################################ 运行状态 ################################

class 机器人运行状态:
    '机器人运行状态的判别联合。每个变体把自己的线上种类写回 kind'
    线上种类=''

@解析数据类(错误=即时通讯连接器配置错误)
class 已停止(机器人运行状态):
    '机器人被关闭'
    线上种类:str=字段(键名='kind',固定为='stopped')

@解析数据类(错误=即时通讯连接器配置错误)
class 平台未开启(机器人运行状态):
    '机器人所在平台没有登记'
    线上种类:str=字段(键名='kind',固定为='unavailable')

@解析数据类(错误=即时通讯连接器配置错误)
class 与其他插件冲突(机器人运行状态):
    '同一身份已经有别的插件在运行机器人'
    线上种类:str=字段(键名='kind',固定为='conflict')

@解析数据类(错误=即时通讯连接器配置错误)
class 启动中(机器人运行状态):
    '适配器正在加载'
    线上种类:str=字段(键名='kind',固定为='starting')

@解析数据类(错误=即时通讯连接器配置错误)
class 运行中(机器人运行状态):
    '适配器已运行；连接状态与头像都可能缺席'
    连接状态:str|None=字段(键名='status',默认值=None)
    头像:str|None=字段(键名='avatar',默认值=None)
    线上种类:str=字段(键名='kind',固定为='running')

@解析数据类(错误=即时通讯连接器配置错误)
class 运行失败(机器人运行状态):
    '选项、密钥或适配器失败'
    原因:str=字段(键名='error')
    线上种类:str=字段(键名='kind',固定为='failed')
