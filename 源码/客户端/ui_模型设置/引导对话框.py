'还没有任何可用提供方时，请用户配置官方 DeepSeek 密钥'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from .存储 import 模型设置状态,提供方行规格,模型设置存储
lazy from pywebbridge.元素 import p,span
lazy from ..ui_基础界面组件 import 组件
lazy from .存储 import (
    操作集,设置模式,模型设置变了,命名空间表,
    模型设置阶段,空闲阶段,加载中阶段,失败阶段,
)
lazy from .提供方编辑器组件 import 提供方编辑器
lazy from .引导模态 import 引导模态,所有样式 as 引导样式
lazy from ..ui_基础界面组件 import 模态样式表
lazy from .样式_官方引导 import 样式模块,所有样式 as 官方样式

__all__=[
    '官方引导对话框','引导快照','就绪度','加载中就绪','提供方就绪',
    '适配器缺席','凭据待填','不可用就绪','引导对话框规格','所有样式',
]

所有样式=(*官方样式,*引导样式,*模态样式表)#引导模态是纯描述，模态与引导那两层的样式要在这里一并交出去


@dataclass(frozen=True)
class 引导快照:
    '官方引导要读的一份模型页快照。缺席字段按空处理'
    阶段:模型设置阶段=空闲阶段()
    凭据错误:object=None
    可写:bool=False
    行列表:tuple=()
    命名空间表:命名空间表=命名空间表()

    @classmethod
    def 从快照(类,快照:模型设置状态|None)->引导快照:
        '把模型页快照收成官方引导要的只读数据'
        if 快照 is None:
            return 类()
        return 类(
            阶段=快照.阶段,
            凭据错误=快照.凭据错误,
            可写=快照.可写 is True,
            行列表=快照.行列表,
            命名空间表=快照.命名空间表,
        )


class 就绪度:
    '官方引导能走到哪一步。读法用 isinstance 分支'


@dataclass(frozen=True)
class 加载中就绪(就绪度):
    '目录还没读出来'


@dataclass(frozen=True)
class 提供方就绪(就绪度):
    '已经有一个可用提供方，引导可以结束'


@dataclass(frozen=True)
class 适配器缺席(就绪度):
    '官方 DeepSeek 路由不在目录里，没什么可引导'


@dataclass(frozen=True)
class 凭据待填(就绪度):
    '官方路由在、设置可写，只差一条密钥'


@dataclass(frozen=True)
class 不可用就绪(就绪度):
    '走到某一步就走不下去了，原因说明是哪一步'
    原因:str=''


@dataclass(frozen=True)
class 引导对话框规格:
    '''官方引导这一轮的只读形状。
    自动与显式缺席时为假；
    快照缺席时按空闲；
    operations 与 schema 必需。'''
    自动:bool=False
    显式:bool=False
    快照:引导快照=引导快照()
    操作:object=None
    模式:object=None

    @classmethod
    def 从原始(类,属性:object,快照:模型设置状态|None)->引导对话框规格:
        '外部份额与快照只在这里读一次，缺席语义见本类说明'
        if type(属性) is not dict:
            raise TypeError('官方引导份额必须是 dict')
        操作=操作集.从原始(属性.get('operations'))
        if 操作 is None:
            raise ValueError('官方引导份额缺少 operations')
        模式=设置模式.从原始(属性.get('schema'))
        if 模式 is None:
            raise ValueError('官方引导份额缺少 schema')
        return 类(
            自动=属性.get('automatic') is True,
            显式=属性.get('explicit') is True,
            快照=引导快照.从快照(快照),
            操作=操作,
            模式=模式,
        )

    def 就绪(自身)->就绪度:
        '任一可用提供方即结束。否则只看官方 DeepSeek 路由能不能填密钥'
        快照=自身.快照
        if isinstance(快照.阶段,失败阶段):
            return 不可用就绪(原因='load-failed')
        if isinstance(快照.阶段,加载中阶段) or isinstance(快照.阶段,空闲阶段):
            if len(快照.行列表)==0:
                return 加载中就绪()
        for 行 in 快照.行列表:
            if 行.可用() is True:
                return 提供方就绪()
        行=自身.官方行()
        if 行 is None:
            return 适配器缺席()
        if 行.条目.活跃 is not True:
            return 不可用就绪(原因='provider-inactive')
        if 快照.凭据错误 != None or 行.凭据 is None:
            return 不可用就绪(原因='credentials-unavailable')
        if 快照.可写 is not True:
            return 不可用就绪(原因='settings-read-only')
        if 行.凭据.可写 is not True:
            return 不可用就绪(原因='credential-read-only')
        return 凭据待填()

    def 官方行(自身)->提供方行规格|None:
        'llm-deepseek 且设置路径为空的官方行。没有时是 None'
        for 候选 in 自身.快照.行列表:
            条目=候选.条目
            if 条目.提供方=='deepseek-official':
                if 条目.设置命名空间=='llm-deepseek':
                    if len(条目.设置路径)==0:
                        return 候选
        return None

    def 该结束(自身,就绪:就绪度)->bool:
        '这一轮该不该结束引导。自动与显式打开时只有走到终点才结束'
        if isinstance(就绪,适配器缺席):
            return True
        if isinstance(就绪,不可用就绪):
            return True
        if 自身.显式 is not True and isinstance(就绪,提供方就绪):
            return True
        if 自身.自动 is True or 自身.显式 is True:
            return False
        return True

    def 可填密钥(自身,就绪:就绪度)->bool:
        '这一轮能不能给出只写密钥卡'
        return isinstance(就绪,提供方就绪) or isinstance(就绪,凭据待填)


class 官方引导对话框(组件):
    '还没有任何可用提供方时，请用户配置官方 DeepSeek 密钥'
    __样式表__=所有样式
    __监听事件__=(模型设置变了,)

    def __init__(自身,属性:dict|None=None):
        '显式打开时直接进入密钥'
        合并=dict(属性 if 属性 is not None else {})
        super().__init__(合并)
        自身.用密钥=合并.get('explicit') is True
        自身.已报完成=False#完成回调会改父级状态，每次引导只报一次

    def 子组件(自身)->tuple:
        '官方 DeepSeek 的只写密钥卡。只在改用密钥且能填时安放'
        规格=自身.重读规格()
        if 自身.用密钥 is not True:
            return ()
        目标=自身.凭据目标(规格)
        if 目标 is None:
            return ()
        return (('编辑器',提供方编辑器,目标),)

    def 渲染(自身)->object:
        '不用密钥时把登录槽放进根里，用密钥时交出引导模态'
        规格=自身.重读规格()
        if 规格.显式 is True and 自身.用密钥 is not True:
            自身.用密钥=True
        就绪=规格.就绪()
        if 规格.该结束(就绪) is True and 自身.已报完成 is not True:
            自身.已报完成=True
            完成=自身.属性.get('complete')
            if 完成 is not None:
                完成()
        if 自身.用密钥 is not True:
            槽节点=自身.取登录槽()
            if 槽节点 is None:
                return span({'style':'display:contents'})
            return 槽节点
        编辑器=自身.取坑('编辑器')
        if 编辑器 is None:
            return span({'style':'display:contents'})
        return 引导模态({
            'title':'添加一个 API Key 开始使用',
            'children':[
                p({'class':'description','data-dsh-css':样式模块},
                    '配置 DeepSeek 官方模型，即可开始使用。'),
                编辑器,
            ],
        })

    def 重读规格(自身)->引导对话框规格:
        '按需加载快照，再算这一轮的规格'
        快照=自身.快照()
        if 快照 is None:
            自身.规格=引导对话框规格.从原始(自身.属性,None)
            return 自身.规格
        if isinstance(快照.阶段,空闲阶段):
            自动=自身.属性.get('automatic') is True
            显式=自身.属性.get('explicit') is True
            if 自动 is True or 显式 is True:
                控制器=自身.控制器()
                if 控制器 is not None:
                    控制器.加载()
                快照=自身.快照()
        自身.规格=引导对话框规格.从原始(自身.属性,快照)
        return 自身.规格

    def 凭据目标(自身,规格:引导对话框规格)->dict|None:
        '官方 DeepSeek 的只写密钥卡份额。就绪度不到就没有'
        就绪=规格.就绪()
        if 规格.可填密钥(就绪) is not True:
            return None
        行=规格.官方行()
        命名空间=规格.快照.命名空间表.取('llm-deepseek')
        if 行 is None or 命名空间 is None:
            return None
        return {
            'provider':行.条目.提供方,
            'displayName':行.条目.显示名,
            'namespace':命名空间,
            'schema':规格.模式,
            'operations':规格.操作,
            'readOnly':False,
            'hideTitle':True,
            'credentialOnly':True,
            'credentialRequired':True,
            'autoFocusCredential':True,
            'cancelLabelKey':'稍后配置',
            'submitLabelKey':'保存并继续',
            'submitBusyLabelKey':'保存中…',
            'onClose':自身.结束凭据,
        }

    def 快照(自身)->模型设置状态|None:
        '这一轮的模型页快照'
        控制器=自身.控制器()
        if 控制器 is None:
            return None
        return 控制器.存储.读快照()

    def 控制器(自身)->模型设置存储|None:
        '模型页的存储'
        return 自身.属性.get('控制器')

    def 取登录槽(自身)->object:
        '外部登录组件优先，没有就留空让模态当唯一内容'
        槽=自身.属性.get('renderSlot')
        if callable(槽) is not True:
            return None
        完成=自身.属性.get('complete')
        return 槽(
            'settings.models.sign-in',
            {'complete':完成,'改用密钥':自身.改用密钥},
        )

    def 改用密钥(自身):
        '登录槽选择改用密钥'
        自身.用密钥=True
        自身.刷新()

    def 结束凭据(自身,已变:object):
        '没保存就完成。保存了就重拉拼合结果'
        控制器=自身.控制器()
        if 已变 is not True:
            完成=自身.属性.get('complete')
            if 完成 is not None:
                完成()
            return
        if 控制器 is not None:
            控制器.加载()
        自身.刷新()
