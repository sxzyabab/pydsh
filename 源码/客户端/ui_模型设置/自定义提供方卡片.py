'声明适配器目录里没有的提供方。路由标识要到提交时才写进设置'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from urllib.parse import urlparse
lazy from pywebbridge.元素 import div,input,option,p,select,span
lazy from ..ui_基础界面组件 import 组件
lazy from .协议标注 import 协议标注
lazy from .密钥判定 import 密钥判定工具,密钥空白
lazy from .密钥输入 import 密钥输入
lazy from .存储 import 操作集,密钥引用工具,已写入,写入冲突
lazy from .模型表行 import 模型草稿
lazy from .模型列表编辑器组件 import 模型列表编辑
lazy from .模型列表编辑器渲染 import 候选对话框
lazy from .编辑器页脚 import 编辑器页脚,模型分区样式,样式模块

__all__=[
    '自定义提供方卡片','自定义提供方规格','字段标','路由注','地址错误注',
    '路由输入框','名称输入框','地址输入框','协议选择框','密钥字段','错误行','提示行',
]

命名空间='llm-pi-ai'
路由模式=re.compile(r'^[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z')


@dataclass(frozen=True)
class 自定义提供方规格:
    '''一张自定义提供方卡的只读形状。
    taken 缺席时是空元组，表示已占用的路由；
    protocols 缺席时是空元组，第一项作为默认协议；
    reasoningLevels 缺席时没有推理档位；
    revision 缺席时不带修订；
    operations 必需；
    readOnly 缺席时不是只读；
    onClose 必需，收到是否已经写入；
    onBusyChange 缺席时不通知外层。'''
    已占:tuple=()
    协议:tuple=()
    推理档位:tuple=()
    修订:object=None
    操作:object=None
    只读:bool=False
    关闭:可调用=None
    忙变:object=None

    @classmethod
    def 从原始(类,属性:object)->自定义提供方规格:
        '外部份额只在这里读一次，缺席语义见本类说明'
        if type(属性) is not dict:
            raise TypeError('自定义提供方份额必须是 dict')
        已占=属性.get('taken',())
        if type(已占) is not list and type(已占) is not tuple:
            已占=()
        协议=属性.get('protocols',())
        if type(协议) is not list and type(协议) is not tuple:
            协议=()
        推理档位=属性.get('reasoningLevels',())
        if type(推理档位) is not list and type(推理档位) is not tuple:
            推理档位=()
        操作=操作集.从原始(属性.get('operations'))
        if 操作 is None:
            raise ValueError('自定义提供方份额缺少 operations')
        if 属性.get('onClose') is None:
            raise ValueError('自定义提供方份额缺少 onClose')
        return 类(
            已占=tuple(已占),
            协议=tuple(协议),
            推理档位=tuple(推理档位),
            修订=属性['revision'] if 'revision' in 属性 else None,
            操作=操作,
            只读=属性.get('readOnly') is True,
            关闭=属性['onClose'],
            忙变=属性['onBusyChange'] if 'onBusyChange' in 属性 else None,
        )


class 自定义提供方卡片(组件):
    '声明适配器目录里没有的提供方。路由标识要到提交时才写进设置'
    __样式表__=模型分区样式

    def __init__(自身,属性:dict):
        '只存参数与本地草稿，不建节点'
        super().__init__(属性)
        自身.规格=自定义提供方规格.从原始(自身.属性)
        自身.打开于=自身.规格.修订
        自身.路由=''
        自身.显示名=''
        自身.基址=''
        自身.协议=''
        if len(自身.规格.协议)>0:
            自身.协议=自身.规格.协议[0]
        自身.密钥草稿=''
        自身.明文=None
        自身.模型=模型草稿()
        自身.列表=None#模型目录的展开与候选
        自身.忙=False
        自身.已提交=False
        自身.失败=None
        自身.提示=None
        自身.就绪=False

    def 渲染(自身)->object:
        '路由、名称、地址、协议、密钥、模型目录与页脚'
        自身.准备校验()
        子=[
            字段标('提供方 ID'),
            路由输入框(自身),
            路由注(自身),
            字段标('显示名称'),
            名称输入框(自身),
            字段标('API 地址'),
            地址输入框(自身),
        ]
        if 自身.基址非法() is True:
            子.append(地址错误注())
        子.append(字段标('API 协议'))
        子.append(协议选择框(自身))
        子.append(字段标('API 密钥'))
        子.append(密钥字段(自身))
        子.append(自身.新建目录节())
        候选=自身.候选层()
        if 候选 is not None:
            子.append(候选)
        if 自身.失败 is not None:
            子.append(错误行(自身.失败))
        if 自身.提示 is not None:
            子.append(提示行(自身.提示))
        子.append(编辑器页脚(自身.计算页脚份额()))
        return div({'class':'editor','data-dsh-css':样式模块},*子)

    def 新建目录节(自身)->object:
        '模型目录长在这张卡里，随草稿一起换'
        if 自身.列表 is None:
            自身.列表=模型列表编辑(自身.刷新)
        return 自身.列表.新建列表节({
            'models':自身.模型.成列表(),
            'onChange':自身.改模型,
            'reasoningLevels':自身.规格.推理档位,
            'probe':自身.计算探询材料(),
            'probeBlocked':自身.探询阻挡(),
            'operations':自身.规格.操作,
            'disabled':自身.禁用(),
            'onBusyChange':自身.列表忙变,
        })

    def 计算探询材料(自身)->dict:
        '一次端点探询要带的参数。密钥有值才带上'
        探询={
            'settingsNs':命名空间,
            'baseURL':自身.基址.strip(),
            'api':自身.协议,
        }
        if len(自身.密钥草稿.strip())>0:
            探询['apiKey']=自身.密钥草稿.strip()
        return 探询

    def 候选层(自身)->object:
        '候选对话框长在这张卡的描述树里，勾选跟着卡片一起换'
        if 自身.列表 is None:
            return None
        return 候选对话框(自身.列表)

    def 准备校验(自身):
        '把路由、地址、模型与密钥一次算成这一轮的事实'
        路由非法=自身.路由非法()
        路由占用=自身.路由占用()
        规范基址=自身.基址.strip()
        模型错=自身.模型.校验()
        if 模型错 is None:
            模型错=自身.模型.校验推理档位()
        密钥错=密钥判定工具.判定(自身.密钥草稿)
        自身.就绪=(
            len(自身.路由)>0 and 路由非法 is False
            and 路由占用 is False and len(规范基址)>0
            and 自身.基址非法() is False and len(自身.模型.行列)>0
            and 模型错 is None and 密钥错 is None
        )
        自身.提示=None
        if 自身.失败 is not None or 自身.就绪 is True:
            return
        if 密钥错 is not None or len(自身.路由)==0:
            return
        if 路由非法 is True or 路由占用 is True:
            return
        if 自身.基址非法() is True:
            return
        if len(规范基址)==0:
            自身.提示='自定义模型 API 需要填写 API 地址。'
            return
        if 模型错 is not None:
            自身.提示=模型错.说明文()
            return
        自身.提示='自定义模型 API 至少需要一个模型。'

    def 路由非法(自身)->bool:
        '路由标识写了但不合约定'
        return len(自身.路由)>0 and 路由模式.match(自身.路由) is None

    def 路由占用(自身)->bool:
        '路由标识已经被别的提供方占了'
        return 自身.路由 in 自身.规格.已占

    def 基址非法(自身)->bool:
        '规范后的地址是不是 http 或 https 且带主机'
        规范=自身.基址.strip()
        if len(自身.基址)==0:
            return False
        解析=urlparse(规范)
        return 解析.scheme not in ('http','https') or 解析.netloc==''

    def 计算页脚份额(自身)->dict:
        '创建与取消。创建在飞时两个钮一起停'
        return {
            'busy':自身.忙,
            'submitDisabled':自身.禁用() or 自身.就绪 is not True,
            'submitLabelKey':'创建提供商',
            'submitBusyLabelKey':'创建中…',
            'onCancel':自身.取消,
            'onSubmit':自身.提交到宿主,
        }

    def 探询阻挡(自身)->str|None:
        '探询被哪一项挡住。没有挡住时是 None'
        if 自身.基址非法() is True:
            return '请输入有效的 HTTP 或 HTTPS 地址。'
        错=密钥判定工具.判定(自身.密钥草稿)
        if type(错) is 密钥空白:
            return '请输入 API 密钥；若该提供商以其他方式鉴权，可以留空。'
        if 错 is not None:
            return 错.说明()
        if len(自身.基址.strip())==0:
            return '请先填写 API 地址，再获取。'
        return None

    def 禁用(自身)->bool:
        '这一轮能不能改'
        return 自身.规格.只读 or 自身.忙

    def 档案禁用(自身)->bool:
        '档案已经写上，路由与名称不再可改'
        return 自身.禁用() or 自身.已提交

    def 通知忙(自身):
        '创建或探询在飞时，外层不要切走'
        if 自身.规格.忙变 is not None:
            自身.规格.忙变(自身.忙 is True)

    def 改路由(自身,事件:object):
        '写入路由草稿并重画，合法性与占用提示跟着更新'
        自身.路由=事件.target.value
        自身.刷新()

    def 改名(自身,事件:object):
        '写入显示名草稿'
        自身.显示名=事件.target.value
        自身.刷新()

    def 改址(自身,事件:object):
        '写入端点草稿并重画，合法性提示与探询门槛跟着更新'
        自身.基址=事件.target.value
        自身.刷新()

    def 改协议(自身,事件:object):
        '写入协议草稿'
        自身.协议=事件.target.value
        自身.刷新()

    def 改密钥(自身,事件:object):
        '只记密钥草稿，换内容就重新遮住。提交后才重画'
        自身.明文=None
        自身.密钥草稿=事件.target.value

    def 切换明文(自身,取值:str|None):
        '在这份草稿上打开或关掉明文'
        自身.明文=取值
        自身.刷新()

    def 改模型(自身,下一:模型草稿):
        '写入模型草稿'
        if type(下一) is not 模型草稿:
            raise TypeError('改模型只收模型草稿')
        自身.模型=下一
        自身.刷新()

    def 列表忙变(自身,忙:object):
        '探询在飞。这一层状态由目录自己管，这里只转告外层'
        自身.通知忙()

    def 取消(自身):
        '关闭。档案已经写上则算变更'
        自身.规格.关闭(自身.已提交)

    def 提交到宿主(自身):
        '创建提供方，密钥另存'
        自身.忙=True
        自身.失败=None
        自身.通知忙()
        自身.刷新()
        引用=密钥引用工具.推导(自身.路由)
        #档案还没写过才写。冲突要求关掉重开。有密钥草稿时另存
        存密钥=len(自身.密钥草稿.strip())>0
        失败=None
        if 自身.已提交 is not True:
            档案={}
            if len(自身.显示名)>0:
                档案['displayName']=自身.显示名
            if 存密钥 is True:
                档案['apiKeyEnv']=引用
            档案['api']=自身.协议
            档案['baseURL']=自身.基址.strip()
            档案['models']=自身.模型.成列表()
            写出=自身.规格.操作.写设置(
                命名空间,
                [{'op':'set','path':['providers',自身.路由],'value':档案}],
                自身.打开于,
            )
            if type(写出) is 写入冲突:
                失败='这张卡片打开期间，这些设置已被其他地方改动。请关闭后重新打开，在当前值上编辑。'
            elif type(写出) is not 已写入:
                失败=写出.消息
            else:
                自身.已提交=True
        if 失败 is None and 存密钥 is True:
            存=自身.规格.操作.存凭据(引用,自身.密钥草稿.strip())
            if 存 is not None:
                失败=存
        自身.忙=False
        自身.通知忙()
        if 失败 is not None:
            自身.失败=失败
            自身.刷新()
            return
        自身.规格.关闭(True)


class 字段标(div):
    '一个字段标签'

    def __init__(自身,文本:str):
        super().__init__(
            {'class':'field','data-dsh-css':样式模块},
            span({'class':'fieldLabel','data-dsh-css':样式模块},文本),
        )


class 路由注(p):
    '路由那一行的注解。非法或已占用时是错误语气，否则是补充说明'

    def __init__(自身,页面:自定义提供方卡片):
        if 页面.路由非法() is True or 页面.路由占用() is True:
            类名='error'
            文='需以小写字母开头，之后可用小写字母、数字和短横线。'
            if 页面.路由非法() is not True:
                文='已有提供商使用了这个 ID。'
        else:
            类名='advancedHint'
            文='以小写字母开头的标识，在请求中唯一标识该提供商，并用于派生凭据名。'
        super().__init__({'class':类名,'data-dsh-css':样式模块},文)


class 地址错误注(p):
    '地址写得不像网址时的那一句'

    def __init__(自身):
        super().__init__({'class':'error','data-dsh-css':样式模块},
            '请输入有效的 HTTP 或 HTTPS 地址。')


class 路由输入框(input):
    '提供方路由标识的输入框'

    def __init__(自身,页面:自定义提供方卡片):
        属性={
            'class':'input',
            'data-dsh-css':样式模块,
            'type':'text',
            'value':页面.路由,
            'placeholder':'acme-gateway',
            'aria-label':'提供方 ID',
            '已变更时':页面.改路由,
        }
        if 页面.档案禁用() is True:
            属性['disabled']=True
        super().__init__(属性)


class 名称输入框(input):
    '显示名称输入框。空着就沿用路由'

    def __init__(自身,页面:自定义提供方卡片):
        占位='显示名称'
        if len(页面.路由)>0:
            占位=页面.路由
        属性={
            'class':'input',
            'data-dsh-css':样式模块,
            'type':'text',
            'value':页面.显示名,
            'placeholder':占位,
            'aria-label':'显示名称',
            '已变更时':页面.改名,
        }
        if 页面.档案禁用() is True:
            属性['disabled']=True
        super().__init__(属性)


class 地址输入框(input):
    '端点地址输入框。协议决定占位样例'

    def __init__(自身,页面:自定义提供方卡片):
        占位='https://gateway.example/v1'
        if 页面.协议=='anthropic-messages':
            占位='https://gateway.example'
        属性={
            'class':'input',
            'data-dsh-css':样式模块,
            'type':'text',
            'value':页面.基址,
            'placeholder':占位,
            'aria-label':'API 地址',
            '已变更时':页面.改址,
        }
        if 页面.基址非法() is True:
            属性['aria-invalid']='true'
        if 页面.档案禁用() is True:
            属性['disabled']=True
        super().__init__(属性)


class 协议选择框(select):
    '协议下拉框'

    def __init__(自身,页面:自定义提供方卡片):
        项列=[]
        for 候选 in 页面.规格.协议:
            项列.append(option({'value':候选},协议标注(候选)))
        属性={
            'class':'input selectInput',
            'data-dsh-css':样式模块,
            'value':页面.协议,
            'aria-label':'API 协议',
            '已变更时':页面.改协议,
        }
        if 页面.档案禁用() is True:
            属性['disabled']=True
        super().__init__(属性,*项列)


class 密钥字段(div):
    '只写的密钥框与格式错误那一行'

    def __init__(自身,页面:自定义提供方卡片):
        子=[密钥输入({
            'value':页面.密钥草稿,
            'placeholder':'输入 API 密钥',
            'aria-label':'API 密钥',
            'disabled':页面.禁用(),
            'onChange':页面.改密钥,
        },页面.明文,页面.切换明文)]
        错=密钥判定工具.判定(页面.密钥草稿)
        if type(错) is 密钥空白:
            子.append(错误行('请输入 API 密钥；若该提供商以其他方式鉴权，可以留空。'))
        elif 错 is not None:
            子.append(错误行(错.说明()))
        super().__init__({'class':'field','data-dsh-css':样式模块},*子)


class 错误行(p):
    '表单里的一句错误'

    def __init__(自身,文本:str):
        super().__init__({'class':'error','data-dsh-css':样式模块},文本)


class 提示行(p):
    '表单里的一句补充说明'

    def __init__(自身,文本:str):
        super().__init__({'class':'advancedHint','data-dsh-css':样式模块},文本)
