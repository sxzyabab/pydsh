'一张提供方卡片：只写密钥，自定义区里是地址、协议和模型目录'
from __future__ import annotations
lazy import copy
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from .模型表行 import 校验结果
lazy from ..ui_基础界面组件 import 组件
lazy from .模型设置规格 import 提供方编辑器规格
lazy from .模型表行 import 模型草稿
lazy from .DeepSeek模型编辑器 import 模型目录编辑
lazy from .模型列表编辑器组件 import 模型列表编辑
lazy from .模型列表编辑器渲染 import 候选对话框
lazy from .存储 import 设置模式选项
lazy from .提供方编辑器渲染 import 提供方编辑器渲染
lazy from .提供方编辑器交互 import 提供方编辑器交互
lazy from .编辑器页脚 import 模型分区样式

__all__=['提供方编辑器']


class 提供方编辑器(提供方编辑器渲染,提供方编辑器交互,组件):
    '一张提供方卡片：只写密钥，自定义区里是地址、协议和模型目录'
    __样式表__=模型分区样式

    def __init__(自身,属性:dict):
        '按份额初始化草稿，再留给本地状态'
        super().__init__(属性)
        自身.规格=提供方编辑器规格.从原始(自身.属性)
        自身.草稿={}
        自身.已提交原稿=None
        自身.期望修订=None
        自身.打开身份=None
        自身.密钥草稿=''
        自身.明文=None#密钥框正揭开的那份草稿，换内容就清掉
        自身.忙=False
        自身.失败=None
        自身.自定义开=False
        自身.目录=None#deepseek 目录的展开与容量原文
        自身.列表=None#pi-ai 目录的挑选、展开与候选
        自身.初始化草稿()

    def 初始化草稿(自身):
        '打开身份变了才从头读草稿'
        规格=自身.规格
        名字=None
        if 规格.命名空间 is not None:
            名字=规格.命名空间.名字
        自身.打开身份=(规格.提供方,名字,规格.设置路径)
        自身.草稿={}
        自身.已提交原稿=None
        自身.期望修订=None
        if 规格.模式 is None or 规格.命名空间 is None:
            return
        子树=规格.模式.取路径(规格.命名空间.用户,规格.设置路径)
        自身.已提交原稿=子树
        自身.期望修订=规格.命名空间.修订
        if type(子树) is dict:
            自身.草稿=copy.deepcopy(子树)

    def 重读规格(自身)->提供方编辑器规格:
        '份额换了就重读。打开身份变了，草稿跟着重开'
        自身.规格=提供方编辑器规格.从原始(自身.属性)
        名字=None
        if 自身.规格.命名空间 is not None:
            名字=自身.规格.命名空间.名字
        身份=(自身.规格.提供方,名字,自身.规格.设置路径)
        if 身份!=自身.打开身份:
            自身.初始化草稿()
        return 自身.规格

    def 候选层(自身)->object:
        '候选对话框长在这张卡的描述树里。候选的勾选要跟着卡片一起换，不能交给子件'
        if 自身.列表 is None:
            return None
        return 候选对话框(自身.列表)

    def 禁用(自身,规格:提供方编辑器规格)->bool:
        '这一轮能不能改'
        return 规格.只读 or 自身.忙

    def 字符串于(自身,记录:object,键名:str)->str|None:
        '空白视作没有这个字段'
        if 记录 is None or 自身.规格.模式 is None:
            return None
        取值=自身.规格.模式.取路径(记录,[键名])
        if type(取值) is str and len(取值.strip())>0:
            return 取值
        return None

    def 回退值(自身,规格:提供方编辑器规格)->object:
        '命名空间里合并后的有效值'
        if 规格.模式 is None or 规格.命名空间 is None:
            return None
        return 规格.模式.取路径(规格.命名空间.设置值,规格.设置路径)

    def 模型行(自身,规格:提供方编辑器规格)->模型草稿:
        '这一轮要在目录里显示的模型草稿'
        已覆盖=规格.模式.有路径(自身.草稿,['models'])
        自定义模型=规格.模式.取路径(自身.草稿,['models'])
        钉住=规格.模式.取路径(
            规格.命名空间.基础,list(规格.设置路径)+['models'])
        继承=None
        if 钉住 is None:
            根模式=规格.模式.再水合(规格.命名空间.模式)
            模型节点=规格.模式.路径节点(
                根模式,list(规格.设置路径)+['models'])
            if type(模型节点) is dict and 'meta' in 模型节点:
                元=模型节点['meta']
                if type(元) is dict and 'default' in 元:
                    继承=元['default']
        return 模型草稿.从原始(自定义模型 if 已覆盖 else 继承)

    def 模型已覆盖(自身,规格:提供方编辑器规格)->bool:
        '用户层有没有自己的模型数组'
        return 规格.模式.有路径(自身.草稿,['models'])

    def 容量默认(自身,规格:提供方编辑器规格,键名:str)->object:
        '目录占位用的那一个继承值。布尔不是容量'
        回退=自身.回退值(规格)
        值=规格.模式.取路径(回退,[键名])
        if type(值) is bool:
            return None
        return 值

    def 校验模型(自身,模型值:object)->校验结果|None:
        '目录行，以及手写路由才检查的推理档位'
        草稿=模型草稿.从原始(模型值)
        错=草稿.校验()
        if 错 is not None:
            return 错
        规格=自身.规格
        if 规格.命名空间 is None or 规格.模式 is None:
            return None
        if 规格.命名空间.名字=='llm-pi-ai' and 规格.声明 is True:
            档=设置模式选项.推理档位(规格.命名空间,规格.模式)
            if len(档)>0:
                return 草稿.校验推理档位()
        return None

    def 目录描述(自身,规格:提供方编辑器规格,布局:str)->object:
        '目录是这张卡里的一段描述，整块随卡片一起换'
        if 布局=='deepseek':
            if 自身.目录 is None:
                自身.目录=模型目录编辑(自身.刷新)
            return 自身.目录.新建目录节({
                'models':自身.模型行(规格).成列表(),
                'overridden':自身.模型已覆盖(规格),
                'disabled':自身.禁用(规格),
                'onChange':自身.改模型,
                'onReset':自身.重置模型,
                'defaultContextWindow':自身.容量默认(规格,'defaultContextWindow'),
                'defaultMaxTokens':自身.容量默认(规格,'maxTokens'),
            })
        if 布局=='pi-ai':
            if 自身.列表 is None:
                自身.列表=模型列表编辑(自身.刷新)
            return 自身.列表.新建列表节(自身.计算列表属性(规格))
        return None

    def 计算列表属性(自身,规格:提供方编辑器规格)->dict:
        'pi-ai 目录这一轮的份额'
        回退=自身.回退值(规格)
        探询基址=自身.字符串于(自身.草稿,'baseURL')
        if 探询基址 is None:
            探询基址=自身.字符串于(回退,'baseURL')
        探询协议=自身.字符串于(自身.草稿,'api')
        if 探询协议 is None:
            探询协议=自身.字符串于(回退,'api')
        密钥值=自身.密钥草稿.strip()
        探询={
            'settingsNs':规格.命名空间.名字,
            'provider':规格.提供方,
        }
        if 探询基址 != None:
            探询['baseURL']=探询基址
        if 探询协议 != None:
            探询['api']=探询协议
        if len(密钥值)>0:
            探询['apiKey']=密钥值
        默认输入=规格.模式.取路径(回退,['defaultInput'])
        return {
            'models':自身.模型行(规格).成列表(),
            'overridden':自身.模型已覆盖(规格),
            'disabled':自身.禁用(规格),
            'onChange':自身.改模型,
            'onReset':自身.重置模型,
            'reasoningLevels':设置模式选项.推理档位(规格.命名空间,规格.模式)
                if 规格.声明 is True else (),
            'defaultInput':默认输入 if type(默认输入) is list else None,
            'catalogProvider':None if 规格.声明 is True else 规格.提供方,
            'probe':探询,
            'probeBlocked':'请输入 API 密钥；留空则保持已存储的密钥。',
            'operations':规格.操作,
            'onBusyChange':自身.列表忙变,
        }
