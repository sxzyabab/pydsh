'''连接器的记录摊成界面读的视图，以及回复智能体草稿与开通请求的转换
视图与派发都是只读值对象；外部 dict 只在入口和出口各转换一次
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.值 import 解析数据类,字段
lazy from .异常 import 即时通讯绑定界面错误
lazy from .链接 import 页面链接工具
if 仅类型检查:
    from ..即时通讯连接器 import 即时通讯连接器

__all__=[
    '等待审批码',
    '工具限制','派发记录','派发草稿',
    '准入方案','所有人准入','仅创建者准入','保留名单准入','机器人准入',
    '平台选项','机器人运行状态','已停止','平台未开启','与其他插件冲突','启动中','运行中','运行失败',
    '机器人视图','机器人修改','开通请求','创建请求',
    '快照阶段','快照加载中','快照就绪','快照读取失败','连接器快照',
    '就绪问题','就绪报告','已就绪','无法检查','未就绪',
]

等待审批码=('review','unreadable')


@解析数据类(错误=即时通讯绑定界面错误)
class 工具限制:
    '派发会话的全局工具限制。None 表示这一侧没有写，序列化时省略'
    允许:tuple[str,...]|None=字段(键名='allow',默认值=None)
    拒绝:tuple[str,...]|None=字段(键名='deny',默认值=None)

    @classmethod
    def 从记录(类,记录:object)->工具限制:
        '把派发记录里的 restrict 字典收成只读值'
        if not isinstance(记录,dict):
            raise 即时通讯绑定界面错误('派发的工具限制必须是对象')
        return 类.解析({
            'allow':记录['allow'] if 'allow' in 记录 else None,
            'deny':记录['deny'] if 'deny' in 记录 else None,
        })


@解析数据类(错误=即时通讯绑定界面错误)
class 派发记录:
    '机器人已存的回复智能体派发配置。四项界面可编辑，输出、投递、提示词与工具限制原样保留'
    预设:str=字段(键名='agentPreset')
    服务商:str=字段(键名='provider')
    模型:str=字段(键名='model')
    工作目录:str=字段(键名='cwd')
    输出:str|None=字段(键名='output',默认值=None)
    投递:str|None=字段(键名='delivery',默认值=None)
    提示词:str|None=字段(键名='prompt',默认值=None)
    限制:工具限制|None=字段(键名='restrict',默认值=None)

    @classmethod
    def 从记录(类,记录:object)->派发记录:
        '从连接器记录的 dispatch 字段构造；未知或残缺形状直接抛出'
        if not isinstance(记录,dict):
            raise 即时通讯绑定界面错误('机器人的派发记录必须是对象')
        限制原始=记录['restrict'] if 'restrict' in 记录 and 记录['restrict'] is not None else None
        return 类.解析({
            'agentPreset':记录['agentPreset'] if 'agentPreset' in 记录 else None,
            'provider':记录['provider'] if 'provider' in 记录 else None,
            'model':记录['model'] if 'model' in 记录 else None,
            'cwd':记录['cwd'] if 'cwd' in 记录 else None,
            'output':记录['output'] if 'output' in 记录 and 记录['output'] is not None else None,
            'delivery':记录['delivery'] if 'delivery' in 记录 and 记录['delivery'] is not None else None,
            'prompt':记录['prompt'] if 'prompt' in 记录 and 记录['prompt'] is not None else None,
            'restrict':None if 限制原始 is None else 工具限制.从记录(限制原始).转字典(),
        })

    def 替换四项(自身,草稿:派发草稿)->派发记录:
        '用草稿整理后的四项替换可编辑字段，其余字段保持原值'
        整理=草稿.整理()
        return 派发记录(
            整理.预设,整理.服务商,整理.模型,整理.工作目录,
            自身.输出,自身.投递,自身.提示词,自身.限制)


class 派发草稿:
    '对话框里正在编辑的回复智能体四项。四项都空白表示这个机器人不设置回复智能体'
    def __init__(自身,预设:str='',服务商:str='',模型:str='',工作目录:str=''):
        '四个字段起步，缺省都是空白'
        自身.预设=预设
        自身.服务商=服务商
        自身.模型=模型
        自身.工作目录=工作目录

    @classmethod
    def 从派发(类,派发:派发记录|None)->派发草稿:
        '从已存的派发记录读出四项；没有派发就是四个空字段'
        if 派发 is None:
            return 类()
        return 类(派发.预设,派发.服务商,派发.模型,派发.工作目录)

    def 改预设(自身,值:str):
        '改派发的预设标识'
        自身.预设=值

    def 改服务商(自身,值:str):
        '改派发的服务商标识'
        自身.服务商=值

    def 改模型(自身,值:str):
        '改派发的模型标识'
        自身.模型=值

    def 改工作目录(自身,值:str):
        '改派发的工作目录'
        自身.工作目录=值

    def 是空草稿(自身)->bool:
        '四个字段去掉空白后都是空，表示这个机器人暂时没有回复智能体'
        for 值 in (自身.预设,自身.服务商,自身.模型,自身.工作目录):
            if 值.strip()!='':
                return False
        return True

    def 整理(自身)->派发草稿:
        '去掉四个字段两端的空白，返回一份新草稿'
        return 派发草稿(
            自身.预设.strip(),自身.服务商.strip(),自身.模型.strip(),自身.工作目录.strip())

    def 问题文(自身)->str|None:
        '一份草稿该拒绝的原因。空草稿不算问题；只填一部分不完整；工作目录不是绝对路径是另一种'
        if 自身.是空草稿():
            return None
        整理=自身.整理()
        for 值 in (整理.预设,整理.服务商,整理.模型,整理.工作目录):
            if 值=='':
                return '请选择 Agent 预设、模型和工作目录'
        路径=整理.工作目录
        绝对=路径.startswith('/') or 路径.startswith('\\\\') or (
            len(路径)>=3 and 路径[0].isalpha() and 路径[1]==':' and 路径[2] in ('\\','/'))
        if 绝对:
            return None
        return '工作目录必须是绝对路径'

    def 生成派发(自身)->派发记录|None:
        '一份合格的草稿变成派发记录。空草稿返回 None，表示去掉回复智能体'
        if 自身.是空草稿():
            return None
        整理=自身.整理()
        return 派发记录(整理.预设,整理.服务商,整理.模型,整理.工作目录)

    def 合并到(自身,原派发:派发记录|None)->派发记录|None:
        '把草稿合并到原派发：四项用新值，其余键保留连接器已有的那一份'
        新派发=自身.生成派发()
        if 新派发 is None or 原派发 is None:
            return 新派发
        return 原派发.替换四项(自身)


################################ 准入 ################################


class 准入方案:
    '机器人准入的三种编辑选择，只在对话框里切换'


@数据类(frozen=True)
class 所有人准入(准入方案):
    '任何能联系到机器人的人都可以与它对话'


@数据类(frozen=True)
class 仅创建者准入(准入方案):
    '只有扫码创建这台机器人的人可以与它对话'


@数据类(frozen=True)
class 保留名单准入(准入方案):
    '保留机器人当前被允许的用户与会话名单'


@解析数据类(错误=即时通讯绑定界面错误)
class 机器人准入:
    '一条机器人的准入：放行的会话、用户、是否可写，以及回复智能体派发'
    会话表:tuple[str,...]=字段(键名='chats')
    用户表:tuple[str,...]=字段(键名='users')
    可写:bool=字段(键名='writable')
    派发:派发记录|None=字段(键名='dispatch')

    @classmethod
    def 从记录(类,记录:object)->机器人准入:
        '从连接器记录的 access 字段构造并校验'
        if not isinstance(记录,dict):
            raise 即时通讯绑定界面错误('机器人的准入必须是对象')
        派发原始=记录['dispatch'] if 'dispatch' in 记录 and 记录['dispatch'] is not None else None
        return 类.解析({
            'chats':记录['chats'] if 'chats' in 记录 else None,
            'users':记录['users'] if 'users' in 记录 else None,
            'writable':记录['writable'] if 'writable' in 记录 else None,
            'dispatch':None if 派发原始 is None else 派发记录.从记录(派发原始).转字典(),
        })

    def 方案(自身,创建者:str|None)->准入方案:
        '按名单与创建者判断对话框该选哪一种准入方案'
        if len(自身.用户表)==0 and len(自身.会话表)==0:
            return 所有人准入()
        if (len(自身.会话表)==0 and len(自身.用户表)==1
                and 创建者 is not None and 自身.用户表[0]==创建者):
            return 仅创建者准入()
        return 保留名单准入()


################################ 运行状态 ################################


class 机器人运行状态:
    '机器人运行状态的判别联合，每个种类对应一个只读变体'

    @classmethod
    def 从记录(类,记录:object)->机器人运行状态:
        '从连接器给的运行状态字典构造对应变体；不认识的种类直接抛出'
        if not isinstance(记录,dict):
            raise 即时通讯绑定界面错误('机器人的运行状态必须是对象')
        种类=记录['kind'] if 'kind' in 记录 else None
        if 种类=='stopped':
            return 已停止()
        if 种类=='unavailable':
            return 平台未开启()
        if 种类=='conflict':
            return 与其他插件冲突()
        if 种类=='starting':
            return 启动中()
        if 种类=='running':
            连接状态=记录['status'] if 'status' in 记录 and 记录['status'] is not None else None
            if 连接状态 is not None and not isinstance(连接状态,str):
                raise 即时通讯绑定界面错误('机器人运行状态的连接状态必须是文本')
            头像=记录['avatar'] if 'avatar' in 记录 and 记录['avatar'] is not None else None
            if 头像 is not None and not isinstance(头像,str):
                raise 即时通讯绑定界面错误('机器人运行状态的头像地址必须是文本')
            return 运行中(连接状态,头像)
        if 种类=='failed':
            原因=记录['error'] if 'error' in 记录 else None
            if not isinstance(原因,str):
                raise 即时通讯绑定界面错误('机器人运行失败的状态缺少文本原因')
            return 运行失败(原因)
        raise 即时通讯绑定界面错误('机器人的运行状态种类无法识别：'+repr(种类))

    def 状态文(自身)->tuple:
        '给页面的一行状态标签与状态点种类'
        if isinstance(自身,已停止):
            return ('已关闭','idle')
        if isinstance(自身,平台未开启):
            return ('平台未开启','warning')
        if isinstance(自身,与其他插件冲突):
            return ('由其他插件运行','error')
        if isinstance(自身,启动中):
            return ('正在启动','ongoing')
        if isinstance(自身,运行失败):
            return ('失败','error')
        if isinstance(自身,运行中):
            if 自身.连接状态=='online':
                return ('在线','done')
            if 自身.连接状态=='offline':
                return ('离线','warning')
            return ('正在连接','ongoing')
        raise 即时通讯绑定界面错误('无法识别的机器人运行状态：'+type(自身).__name__)

    def 头像地址(自身)->str|None:
        '运行中的机器人上报的头像地址；其余状态没有'
        if isinstance(自身,运行中):
            return 自身.头像
        if isinstance(自身,(已停止,平台未开启,与其他插件冲突,启动中,运行失败)):
            return None
        raise 即时通讯绑定界面错误('无法识别的机器人运行状态：'+type(自身).__name__)

    def 失败原因(自身)->str|None:
        '失败状态的原因文字；其余状态没有'
        if isinstance(自身,运行失败):
            return 自身.原因
        if isinstance(自身,(已停止,平台未开启,与其他插件冲突,启动中,运行中)):
            return None
        raise 即时通讯绑定界面错误('无法识别的机器人运行状态：'+type(自身).__name__)


@解析数据类(错误=即时通讯绑定界面错误)
class 已停止(机器人运行状态):
    '机器人被关闭'
    线上种类:str=字段(键名='kind',固定为='stopped')


@解析数据类(错误=即时通讯绑定界面错误)
class 平台未开启(机器人运行状态):
    '机器人所在平台没有登记'
    线上种类:str=字段(键名='kind',固定为='unavailable')


@解析数据类(错误=即时通讯绑定界面错误)
class 与其他插件冲突(机器人运行状态):
    '同一身份已经有别的插件在运行机器人'
    线上种类:str=字段(键名='kind',固定为='conflict')


@解析数据类(错误=即时通讯绑定界面错误)
class 启动中(机器人运行状态):
    '适配器正在加载'
    线上种类:str=字段(键名='kind',固定为='starting')


@解析数据类(错误=即时通讯绑定界面错误)
class 运行中(机器人运行状态):
    '适配器已运行；连接状态与头像都可能缺席'
    连接状态:str|None=字段(键名='status',默认值=None)
    头像:str|None=字段(键名='avatar',默认值=None)
    线上种类:str=字段(键名='kind',固定为='running')


@解析数据类(错误=即时通讯绑定界面错误)
class 运行失败(机器人运行状态):
    '选项、密钥或适配器失败'
    原因:str=字段(键名='error')
    线上种类:str=字段(键名='kind',固定为='failed')


################################ 平台选项与视图 ################################


@数据类(frozen=True)
class 平台选项:
    '机器人平台选项里界面能读写的标量项'
    条目:tuple

    @classmethod
    def 从记录(类,记录:object)->平台选项:
        '从连接器记录的 options 字段收出标量项；非标量值界面不保留'
        if not isinstance(记录,dict):
            raise 即时通讯绑定界面错误('机器人的平台选项必须是对象')
        条目=[]
        for 键,值 in 记录.items():
            if not isinstance(键,str):
                raise 即时通讯绑定界面错误('平台选项的键必须是字符串')
            if isinstance(值,(str,int,float,bool)):
                条目.append((键,值))
        return 类(tuple(条目))

    def 获取值(自身,键:str)->str|int|float|bool|None:
        '按线上键名查一项标量选项；没有就是 None'
        for 条目 in 自身.条目:
            if 条目[0]==键:
                return 条目[1]
        return None

    def 转记录(自身)->dict:
        '写回连接器用的选项字典'
        return dict(自身.条目)


@数据类(frozen=True)
class 机器人视图:
    '一条机器人摊成界面读的值。密钥不在其中，选项只留标量项'
    标识:str
    平台:str
    名称:str
    应用标识:str
    启用:bool
    选项:平台选项
    准入:机器人准入
    运行状态:机器人运行状态
    创建时刻:int
    更新时刻:int
    创建者:str|None=None
    创建者头像:str|None=None

    @classmethod
    def 从记录(类,连接器:即时通讯连接器,记录:object)->机器人视图:
        '从连接器记录构造一条完整视图；状态与头像也从连接器读一次'
        if not isinstance(记录,dict):
            raise 即时通讯绑定界面错误('机器人记录必须是对象')
        必需=('id','platform','label','appId','enabled','options','access','createdAt','updatedAt')
        for 键 in 必需:
            if 键 not in 记录:
                raise 即时通讯绑定界面错误('机器人记录缺少字段 '+键)
        标识=记录['id']
        平台=记录['platform']
        名称=记录['label']
        应用标识=记录['appId']
        for 值 in (标识,平台,名称,应用标识):
            if not isinstance(值,str):
                raise 即时通讯绑定界面错误('机器人的标识、平台、名称与应用标识必须是文本')
        启用=记录['enabled']
        if not isinstance(启用,bool):
            raise 即时通讯绑定界面错误('机器人的启用标志必须是布尔值')
        创建时刻=记录['createdAt']
        更新时刻=记录['updatedAt']
        if (isinstance(创建时刻,bool) or not isinstance(创建时刻,int)
                or isinstance(更新时刻,bool) or not isinstance(更新时刻,int)):
            raise 即时通讯绑定界面错误('机器人的创建与更新时刻必须是整数毫秒')
        创建者=None
        if 'owner' in 记录 and 记录['owner'] is not None:
            if not isinstance(记录['owner'],str):
                raise 即时通讯绑定界面错误('机器人的创建者必须是文本')
            创建者=记录['owner']
        创建者头像=None
        if 创建者 is not None:
            头像=连接器.用户头像(标识,创建者)
            if 头像 is not None and not isinstance(头像,str):
                raise 即时通讯绑定界面错误('创建者头像地址必须是文本')
            创建者头像=头像
        选项=平台选项.从记录(记录['options'])
        准入=机器人准入.从记录(记录['access'])
        运行状态=机器人运行状态.从记录(连接器.机器人状态(标识))
        return 类(
            标识,平台,名称,应用标识,启用,选项,准入,运行状态,
            创建时刻,更新时刻,创建者,创建者头像)

    def 准入方案(自身)->准入方案:
        '这台机器人当前该在对话框里选中的准入方案'
        return 自身.准入.方案(自身.创建者)

    def 编辑准入(自身,方案:准入方案,草稿:派发草稿)->机器人准入:
        '按编辑对话框选的方案和草稿生成新的准入；三个分支都可写'
        新派发=草稿.合并到(自身.准入.派发)
        if isinstance(方案,所有人准入):
            return 机器人准入((),(),True,新派发)
        if isinstance(方案,仅创建者准入):
            if 自身.创建者 is None:
                raise 即时通讯绑定界面错误('这台机器人没有创建者，不能设为仅创建者可见')
            return 机器人准入((),(自身.创建者,),True,新派发)
        if isinstance(方案,保留名单准入):
            return 机器人准入(自身.准入.会话表,自身.准入.用户表,True,新派发)
        raise 即时通讯绑定界面错误('无法识别的准入方案：'+type(方案).__name__)


################################ 请求与补丁 ################################


@解析数据类(错误=即时通讯绑定界面错误)
class 机器人修改:
    '更新一条机器人的补丁；None 表示不改这一项'
    名称:str|None=字段(键名='label',默认值=None)
    启用:bool|None=字段(键名='enabled',默认值=None)
    准入:机器人准入|None=字段(键名='access',默认值=None)


@数据类(frozen=True)
class 开通请求:
    '扫码开通机器人交给连接器的完整请求'
    平台:str
    名称:str
    选项:平台选项
    启用:bool
    准入:机器人准入
    加入创建者:bool

    def 转记录(自身)->dict:
        '写回连接器开通接口的驼峰字典'
        return {
            'platform':自身.平台,
            'label':自身.名称,
            'options':自身.选项.转记录(),
            'enabled':自身.启用,
            'admitOwner':自身.加入创建者,
            'access':自身.准入.转字典(),
        }


@数据类(frozen=True)
class 创建请求:
    '用已有凭据创建机器人交给连接器的完整请求'
    平台:str
    名称:str
    应用标识:str
    密钥:str
    选项:平台选项
    准入:机器人准入

    def 转记录(自身)->dict:
        '写回连接器创建接口的驼峰字典'
        return {
            'platform':自身.平台,
            'label':自身.名称,
            'appId':自身.应用标识,
            'secret':自身.密钥,
            'options':自身.选项.转记录(),
            'access':自身.准入.转字典(),
        }


################################ 快照 ################################


class 快照阶段:
    '机器人清单快照所处阶段'


@数据类(frozen=True)
class 快照加载中(快照阶段):
    '还没有读到第一份快照'


@数据类(frozen=True)
class 快照就绪(快照阶段):
    '快照正在跟随连接器'


@数据类(frozen=True)
class 快照读取失败(快照阶段):
    '读机器人清单失败，页面给重试'


@数据类(frozen=True)
class 连接器快照:
    '机器人页一轮渲染读取的完整快照：阶段、平台清单与机器人视图列'
    阶段:快照阶段
    平台:tuple
    机器人:tuple

    @classmethod
    def 初始(类)->连接器快照:
        '第一次读取之前的加载中快照'
        return 类(快照加载中(),(),())

    @classmethod
    def 读取失败(类)->连接器快照:
        '读取失败后的空快照，页面据此给重试'
        return 类(快照读取失败(),(),())

    @classmethod
    def 从连接器(类,连接器:即时通讯连接器)->连接器快照:
        '一次读齐平台清单与全部机器人视图，入口外部字典只在这里解析'
        原始平台=连接器.平台标识表()
        if not isinstance(原始平台,list) or any(not isinstance(项,str) for 项 in 原始平台):
            raise 即时通讯绑定界面错误('连接器的平台清单必须是字符串列表')
        原始机器人=连接器.列出机器人()
        if not isinstance(原始机器人,list):
            raise 即时通讯绑定界面错误('连接器的机器人清单必须是列表')
        机器人列=tuple(机器人视图.从记录(连接器,记录) for 记录 in 原始机器人)
        return 类(快照就绪(),tuple(原始平台),机器人列)

    def 找机器人(自身,标识:str)->机器人视图|None:
        '按标识找一条机器人；没有就是 None'
        for 机器人 in 自身.机器人:
            if 机器人.标识==标识:
                return 机器人
        return None


################################ 就绪报告 ################################


@解析数据类(错误=即时通讯绑定界面错误)
class 就绪问题:
    '应用未就绪的一条原因；项列和修复地址都可能缺席'
    码:str=字段(键名='code')
    消息:str=字段(键名='message')
    项列:tuple[str,...]|None=字段(键名='items',默认值=None)
    地址:str|None=字段(键名='url',默认值=None)

    @classmethod
    def 从记录(类,记录:object)->就绪问题:
        '把连接器就绪报告里的一条问题收成只读值'
        if not isinstance(记录,dict):
            raise 即时通讯绑定界面错误('就绪问题必须是对象')
        return 类.解析({
            'code':记录['code'] if 'code' in 记录 else None,
            'message':记录['message'] if 'message' in 记录 else None,
            'items':记录['items'] if 'items' in 记录 and 记录['items'] is not None else None,
            'url':记录['url'] if 'url' in 记录 and 记录['url'] is not None else None,
        })

    def 是等待审批(自身)->bool:
        '这条问题在等别人审批，不是等用户去改应用'
        return 自身.码 in 等待审批码

    def 去掉地址(自身)->就绪问题:
        '复制出一条不带修复地址的问题'
        return 就绪问题(自身.码,自身.消息,自身.项列,None)


class 就绪报告:
    '机器人应用配置的就绪报告：已就绪、待处理问题或无法检查'

    @classmethod
    def 从连接器记录(类,记录:object)->就绪报告:
        '把连接器返回的就绪字典解析成对应变体，并摘掉浏览器不能打开的修复链接'
        if not isinstance(记录,dict):
            raise 即时通讯绑定界面错误('机器人就绪报告必须是对象')
        种类=记录['kind'] if 'kind' in 记录 else None
        if 种类=='ready':
            return 已就绪()
        if 种类=='unknown':
            原因=记录['error'] if 'error' in 记录 else None
            if not isinstance(原因,str):
                raise 即时通讯绑定界面错误('无法检查的就绪报告缺少文本原因')
            return 无法检查(原因)
        if 种类=='incomplete':
            原始问题列=记录['issues'] if 'issues' in 记录 else None
            if not isinstance(原始问题列,list):
                raise 即时通讯绑定界面错误('未就绪报告缺少问题列表')
            问题列=[]
            for 原始问题 in 原始问题列:
                问题=就绪问题.从记录(原始问题)
                if 问题.地址 is not None and not 页面链接工具.可打开页面(问题.地址):
                    问题=问题.去掉地址()
                问题列.append(问题)
            return 未就绪(tuple(问题列))
        raise 即时通讯绑定界面错误('机器人就绪报告的种类无法识别：'+repr(种类))


@数据类(frozen=True)
class 已就绪(就绪报告):
    '应用已配置完成'


@数据类(frozen=True)
class 无法检查(就绪报告):
    '平台无法检查配置，原因是平台给的那句话'
    原因:str


@数据类(frozen=True)
class 未就绪(就绪报告):
    '应用还有待处理的问题'
    问题列:tuple

    def 是全部等待审批(自身)->bool:
        '每一条问题都在等别人审批；空清单按全等待处理'
        等待=True
        for 问题 in 自身.问题列:
            if not 问题.是等待审批():
                等待=False
        return 等待
