'一行模型：标识、显示名，展开后是容量和输入类型'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,input,label,span
lazy from ..ui_基础界面组件 import 图标
lazy from .模型输入类型 import 输入类型
lazy from .模型推理强度 import 推理区,推理条目
lazy from .编辑器页脚 import 样式模块

__all__=[
    '模型行数据','模型草稿','校验结果','容量文本工具','模型表编辑',
    '模型表行规格','模型行','文本框','容量框','展开按钮','删除按钮',
]

容量模式=re.compile(r'^(\d+(?:\.\d+)?)([km])?$',re.IGNORECASE)


################################ 容量文本 ################################

class 容量文本工具:
    '容量在设置文档里是数字，在输入框里是短写文本。两边的换算只在这里'

    @staticmethod
    def 解析(文本:str)->int|float|None:
        '空着表示继承。读不出的容量是 NaN，留给保存时点名这一行'
        修剪=文本.strip()
        if len(修剪)==0:
            return None
        匹配=容量模式.match(修剪)
        if 匹配 is None:
            return float('nan')
        后缀=匹配.group(2)
        缩放=float(匹配.group(1))
        if type(后缀) is str and 后缀.lower()=='k':
            缩放=缩放*1000
        if type(后缀) is str and 后缀.lower()=='m':
            缩放=缩放*1000000
        if 缩放>=0:
            圆整=int(缩放+0.5)
        else:
            圆整=int(缩放-0.5)
        if abs(缩放-圆整)<1e-6:
            return 圆整
        return 缩放

    @staticmethod
    def 格式化(值:object)->str:
        '能整除 M 或 K 就用后缀。不是正整数就原样'
        if type(值) is bool:
            return str(值)
        整数=None
        if type(值) is int:
            整数=值
        elif type(值) is float and 值==值 and 值==int(值):
            整数=int(值)
        if 整数 is None or 整数<=0:
            return str(值)
        if 整数%1000000==0:
            return str(整数//1000000)+'M'
        if 整数%1000==0:
            return str(整数//1000)+'K'
        return str(整数)

    @staticmethod
    def 框内文本(值:object)->str:
        '容量输入框里的存量文本。不是数字就写空，让占位说话'
        if type(值) is int or type(值) is float:
            if type(值) is not bool:
                return 容量文本工具.格式化(值)
        return ''

    @staticmethod
    def 占位(默认:object)->str:
        '占位是继承值的短写，没有继承值就用提示'
        if type(默认) is int or type(默认) is float:
            if type(默认) is not bool:
                return 容量文本工具.格式化(默认)
        return '使用提供商默认值'

    @staticmethod
    def 是正整数(值:object)->bool:
        '适配器只接受正整数容量。布尔不算数'
        if type(值) is int:
            return 值>0
        if type(值) is float and 值==值 and 值==int(值):
            return int(值)>0
        return False


################################ 模型行 ################################

@dataclass(frozen=True)
class 模型行数据:
    '''设置文档里的一行模型。
    字段按原顺序原样带着，不认识的字段也不丢。字段值是外部配置的原始 JSON，
    属白名单边界，不在这里包装；行本身不可变，改字段一律造新行。'''
    字段:tuple=()

    @classmethod
    def 从原始(类,值:object)->模型行数据:
        '把一个模型字典收成行。不是对象时收成空行'
        if type(值) is 类:
            return 值
        if type(值) is not dict:
            return 类()
        字段=[]
        for 键,值项 in 值.items():
            字段.append((键,值项))
        return 类(字段=tuple(字段))

    @classmethod
    def 空行(类,标识:str='')->模型行数据:
        '新加的一行只有一个标识'
        return 类(字段=(('id',标识),))

    def 成字典(自身)->dict:
        '写回设置文档的一行'
        结果={}
        for 键,值 in 自身.字段:
            结果[键]=值
        return 结果

    def 有(自身,键:str)->bool:
        '这一行写了这个字段'
        for 名,值 in 自身.字段:
            if 名==键:
                return True
        return False

    def 取(自身,键:str)->object:
        '这个字段的值。没写时是 None'
        for 名,值 in 自身.字段:
            if 名==键:
                return 值
        return None

    def 文本(自身,键:str)->str:
        '这个字段的文本。不是字符串就当空'
        值=自身.取(键)
        if type(值) is str:
            return 值
        return ''

    def 输入列(自身,字段:str)->tuple:
        '这个输入类型字段的已选种类。缺席时是空元组'
        值=自身.取(字段)
        if type(值) is list or type(值) is tuple:
            return tuple(值)
        return ()

    def 取推理条目(自身)->推理条目|None:
        '这一行的推理档位声明。字段不在时没有这份声明'
        if 自身.有('reasoningEfforts') is not True:
            return None
        return 推理条目.从值(自身.取('reasoningEfforts'))

    def 设(自身,键:str,值:object)->模型行数据:
        '写入一个字段。新字段排到末尾'
        字段=[]
        写过=False
        for 名,原值 in 自身.字段:
            if 名==键:
                字段.append((名,值))
                写过=True
            else:
                字段.append((名,原值))
        if 写过 is not True:
            字段.append((键,值))
        return 模型行数据(字段=tuple(字段))

    def 删(自身,键:str)->模型行数据:
        '去掉一个字段。没写时原样返回'
        字段=[]
        for 名,值 in 自身.字段:
            if 名!=键:
                字段.append((名,值))
        return 模型行数据(字段=tuple(字段))

    def 写输入类型(自身,字段:str,已选:tuple)->模型行数据:
        '把新的输入类型写进行。DeepSeek 去掉图片时同时丢掉图片限额'
        下一=自身.设(字段,list(已选))
        if 字段=='inputModalities' and 'image' not in 已选:
            下一=下一.删('imagePixelBudget').删('imageTargetBytes')
        return 下一


@dataclass(frozen=True)
class 校验结果:
    '一份模型数组里第一处不合法的地方'
    序号:int=0
    说明:str=''

    def 说明文(自身)->str:
        '界面上那一行错误。序号按人类从 1 数'
        return '模型 '+str(自身.序号+1)+': '+自身.说明


@dataclass(frozen=True)
class 模型草稿:
    '一份模型数组的设置值。行按顺序排'
    行列:tuple=()

    @classmethod
    def 从原始(类,值:object)->模型草稿:
        '列表收成行，非对象项换成空行。其余类型当空表'
        if type(值) is 类:
            return 值
        if type(值) is not list and type(值) is not tuple:
            return 类()
        行列=[]
        for 项 in 值:
            行列.append(模型行数据.从原始(项))
        return 类(行列=tuple(行列))

    def 成列表(自身)->list:
        '写回设置文档的模型数组'
        结果=[]
        for 行 in 自身.行列:
            结果.append(行.成字典())
        return 结果

    def 取(自身,序号:int)->模型行数据|None:
        '第几行。越界时是 None'
        if 序号<0 or 序号>=len(自身.行列):
            return None
        return 自身.行列[序号]

    def 换行(自身,序号:int,行:模型行数据)->模型草稿:
        '整行替换，保留这一行以外的模型'
        行列=[]
        下标=0
        for 项 in 自身.行列:
            if 下标==序号:
                行列.append(行)
            else:
                行列.append(项)
            下标=下标+1
        return 模型草稿(行列=tuple(行列))

    def 改字段(自身,序号:int,键:str,值:object)->模型草稿:
        '改一行里的一个字段。值为 None 就从行里拿掉'
        行=自身.取(序号)
        if 行 is None:
            return 自身
        if 值 is None:
            return 自身.换行(序号,行.删(键))
        return 自身.换行(序号,行.设(键,值))

    def 删行(自身,序号:int)->模型草稿:
        '去掉这一行'
        行列=[]
        下标=0
        for 项 in 自身.行列:
            if 下标!=序号:
                行列.append(项)
            下标=下标+1
        return 模型草稿(行列=tuple(行列))

    def 加行(自身,行:模型行数据)->模型草稿:
        '末尾接一行'
        return 模型草稿(行列=自身.行列+(行,))

    def 标识集(自身)->set:
        '各行标识的集合，用来判断目录里哪些模型还没有'
        结果=set()
        for 行 in 自身.行列:
            结果.add(行.文本('id'))
        return 结果

    def 校验(自身)->校验结果|None:
        '整张表里标识去空白后不能重复。没写的名称和窗口不查'
        见过=set()
        序号=0
        for 行 in 自身.行列:
            标识=行.文本('id').strip()
            if len(标识)==0:
                return 校验结果(序号=序号,说明='模型 ID 不能为空。')
            if 标识 in 见过:
                return 校验结果(序号=序号,说明='模型 ID 不能重复。')
            见过.add(标识)
            if 行.有('name'):
                名称=行.取('name')
                if type(名称) is not str or len(名称)==0:
                    return 校验结果(序号=序号,说明='显示名称不能为空。')
            if 行.有('contextWindow'):
                if 容量文本工具.是正整数(行.取('contextWindow')) is not True:
                    return 校验结果(
                        序号=序号,
                        说明='上下文窗口必须是正数，例如 131072、256K 或 1M。')
            if 行.有('maxTokens'):
                if 容量文本工具.是正整数(行.取('maxTokens')) is not True:
                    return 校验结果(
                        序号=序号,
                        说明='最大输出 token 数必须是正数，例如 8192、64K 或 1M。')
            序号=序号+1
        return None

    def 校验推理档位(自身)->校验结果|None:
        '手写路由的推理档位。第一行不合法就返回行号和说明'
        序号=0
        for 行 in 自身.行列:
            条目=行.取推理条目()
            if 条目 is not None:
                if 条目.非法() is True:
                    return 校验结果(
                        序号=序号,
                        说明='关闭以外的档位都需要填写 API 参数值，且参数值不能为空字符串。')
                if 条目.有思考() is not True:
                    return 校验结果(
                        序号=序号,
                        说明='至少添加一个关闭以外的档位；不需要思考请关闭推理等级。')
            序号=序号+1
        return None


################################ 表级本地状态 ################################

class 模型表编辑:
    '一份模型表的本地视图：哪些行展开、容量框里键入中的原文。刷新由持有它的卡给'

    def __init__(自身,刷新:可调用):
        '开合与键入缓冲都留在这里，卡一刷新就按它重画'
        自身.刷新=刷新#开合这类纯本地变化不换数据，只要重画这一张卡
        自身.已展开=set()
        自身.缓冲={}

    def 重置(自身):
        '清掉展开与键入缓冲'
        自身.已展开=set()
        自身.缓冲={}

    def 展开(自身,序号:int)->bool:
        '这一行现在是不是展开的'
        return 序号 in 自身.已展开

    def 切换展开(自身,序号:int):
        '开着就收，收着就开'
        if 序号 in 自身.已展开:
            自身.已展开.remove(序号)
        else:
            自身.已展开.add(序号)
        自身.刷新()

    def 容量文本(自身,序号:int,行:模型行数据,字段:str)->str:
        '键入中的原文，否则把存量拼短'
        键=(序号,字段)
        if 键 in 自身.缓冲:
            return 自身.缓冲[键]
        return 容量文本工具.框内文本(行.取(字段))

    def 记容量(自身,序号:int,字段:str,文本:str):
        '记下这一格的键入原文'
        自身.缓冲[(序号,字段)]=文本

    def 行删后移(自身,序号:int):
        '删掉一行后，后面的展开与键入缓冲跟着行号减一'
        新展开=set()
        for 在 in 自身.已展开:
            if 在<序号:
                新展开.add(在)
            elif 在>序号:
                新展开.add(在-1)
        自身.已展开=新展开
        新缓冲={}
        for (在,字段),文 in 自身.缓冲.items():
            if 在==序号:
                continue
            if 在>序号:
                新缓冲[(在-1,字段)]=文
            else:
                新缓冲[(在,字段)]=文
        自身.缓冲=新缓冲


################################ 行份额 ################################

@dataclass(frozen=True)
class 容量件:
    '一行里一个容量字段的份额：值、占位与变更回调'
    值:object=None
    占位:str=''
    变更:可调用=None

    @classmethod
    def 从原始(类,属性:dict,字段:str)->容量件:
        '读出容量字段。缺席时值是 None，占位是空串'
        容=属性[字段] if 字段 in 属性 else None
        if type(容) is not dict:
            return 类()
        占位=''
        if 'placeholder' in 容 and 容['placeholder'] != None:
            占位=str(容['placeholder'])
        return 类(
            值=容['value'] if 'value' in 容 else None,
            占位=占位,
            变更=容['onChange'] if 'onChange' in 容 else None,
        )


@dataclass(frozen=True)
class 模型表行规格:
    '''一行模型的只读形状。
    model 缺席或不是对象时按空行；
    position 缺席时无障碍名不带序号；
    disabled 与 expanded 缺席时为假；
    inputField 缺席时是 input，inputFallback 缺席时没有继承值；
    inputLoading 为真时输入类型不可改；
    reasoningLevels 缺席时没有推理档位；
    字段变更、输入变更、推理变更、展开与删除回调都必需。'''
    模型:模型行数据=模型行数据()
    位置:object=None
    禁用:bool=False
    展开:bool=False
    输入字段:str='input'
    输入回退:object=None
    输入载入中:bool=False
    推理档位:tuple=()
    上下文窗口:容量件=容量件()
    最大输出:容量件=容量件()
    字段变更:可调用=None
    标识落定:object=None
    输入变更:可调用=None
    推理变更:可调用=None
    展开切换:可调用=None
    删除:可调用=None

    @classmethod
    def 从原始(类,属性:object)->模型表行规格:
        '外部份额只在这里读一次，缺席语义见本类说明'
        if type(属性) is not dict:
            raise TypeError('模型表行份额必须是 dict')
        for 键 in ('onFieldChange','onInputChange','onReasoningChange',
                   'onToggle','onRemove'):
            if 属性.get(键) is None:
                raise ValueError('模型表行份额缺少 '+键)
        输入字段=属性['inputField'] if 'inputField' in 属性 else None
        if type(输入字段) is not str:
            输入字段='input'
        输入回退=None
        回退=属性['inputFallback'] if 'inputFallback' in 属性 else None
        if type(回退) is list or type(回退) is tuple:
            输入回退=tuple(回退)
        推理档位=属性['reasoningLevels'] if 'reasoningLevels' in 属性 else ()
        if type(推理档位) is not list and type(推理档位) is not tuple:
            推理档位=()
        return 类(
            模型=模型行数据.从原始(属性['model'] if 'model' in 属性 else None),
            位置=属性['position'] if 'position' in 属性 else None,
            禁用=属性.get('disabled') is True,
            展开=属性.get('expanded') is True,
            输入字段=输入字段,
            输入回退=输入回退,
            输入载入中=属性.get('inputLoading') is True,
            推理档位=tuple(推理档位),
            上下文窗口=容量件.从原始(属性,'contextWindow'),
            最大输出=容量件.从原始(属性,'maxTokens'),
            字段变更=属性['onFieldChange'],
            标识落定=属性['onIdBlur'] if 'onIdBlur' in 属性 else None,
            输入变更=属性['onInputChange'],
            推理变更=属性['onReasoningChange'],
            展开切换=属性['onToggle'],
            删除=属性['onRemove'],
        )


################################ 行节点 ################################

class 展开按钮(button):
    '展开或收起这一行的选项'

    def __init__(自身,规格:模型表行规格):
        子=[图标('chevron-down-14' if 规格.展开 else 'chevron-right-14',{})]
        super().__init__({
            'type':'button',
            'class':'iconButton',
            'data-dsh-css':样式模块,
            'aria-label':'模型选项'+' '+str(规格.位置),
            'aria-expanded':'true' if 规格.展开 else 'false',
            'title':'模型选项',
            '被点击时':规格.展开切换,
        },*子)


class 删除按钮(button):
    '删掉这一行'

    def __init__(自身,规格:模型表行规格):
        属性={
            'type':'button',
            'class':'iconButton iconButtonDanger',
            'data-dsh-css':样式模块,
            'aria-label':'删除模型'+' '+str(规格.位置),
            'title':'删除模型',
            '被点击时':规格.删除,
        }
        if 规格.禁用 is True:
            属性['disabled']=True
        super().__init__(属性,图标('trash-16',{'size':14}))


class 模型行(div):
    '一行模型。展开区按这一轮的开合长在同一个根里'

    def __init__(自身,属性:object):
        规格=模型表行规格.从原始(属性)
        模型=规格.模型
        行子=[
            文本框(规格,'id','模型 ID',模型.文本('id')),
            文本框(规格,'name','显示名称',模型.文本('name')),
            展开按钮(规格),
            删除按钮(规格),
        ]
        子节点=[div({'class':'modelRow','data-dsh-css':样式模块},*行子)]
        #展开时才把窗口、输出上限、输入类型和推理挂上
        if 规格.展开 is True:
            区子=[
                容量框(规格,'contextWindow','上下文窗口',规格.上下文窗口),
                容量框(规格,'maxTokens','最大输出 token 数',规格.最大输出),
                输入类型({
                    '已选':模型.输入列(规格.输入字段),
                    'field':规格.输入字段,
                    'fallback':规格.输入回退,
                    'position':规格.位置,
                    'disabled':规格.禁用 or 规格.输入载入中,
                    'onChange':规格.输入变更,
                }),
            ]
            if len(规格.推理档位)>0:
                区子.append(推理区({
                    '条目':模型.取推理条目(),
                    'levels':规格.推理档位,
                    'position':规格.位置,
                    'disabled':规格.禁用,
                    'onChange':规格.推理变更,
                }))
            子节点.append(div({'class':'modelAdvanced','data-dsh-css':样式模块},*区子))
        super().__init__({'class':'modelEntry','data-dsh-css':样式模块},*子节点)


class 文本框(input):
    '标识或显示名的输入框。提交时才写回，键入中途不换节点'

    def __init__(自身,规格:模型表行规格,字段:str,标签:str,取值:object):
        def 字段变更(事件:object):
            '名称清空就从档案拿掉；标识保留空串'
            提交值=事件.target.value
            if 字段=='name' and 提交值=='':
                规格.字段变更(字段,None)
                return
            规格.字段变更(字段,提交值)

        框属性={
            'class':'input',
            'data-dsh-css':样式模块,
            'type':'text',
            'value':取值 if type(取值) is str else '',
            'placeholder':标签,
            'aria-label':标签+' '+str(规格.位置),
            '已变更时':字段变更,
        }
        if 规格.禁用 is True:
            框属性['disabled']=True
        if 字段=='id' and 规格.标识落定 is not None:
            框属性['失焦时']=规格.标识落定
        super().__init__(框属性)


class 容量框(label):
    '容量输入框。根是带标题的 label，值不是字符串时写空'

    def __init__(自身,规格:模型表行规格,字段:str,标签:str,件:容量件):
        def 容量变更(事件:object):
            '容量提交时交给这一行对应的回调'
            if 件.变更 is not None:
                件.变更(事件.target.value)

        框属性={
            'class':'input',
            'data-dsh-css':样式模块,
            'type':'text',
            'inputmode':'numeric',
            'value':'' if 件.值 is None else str(件.值),
            'placeholder':'' if 件.占位 is None else str(件.占位),
            'aria-label':标签+' '+str(规格.位置),
            '已变更时':容量变更,
        }
        if 规格.禁用 is True:
            框属性['disabled']=True
        super().__init__(
            {'class':'modelField','data-dsh-css':样式模块},
            span({'class':'modelFieldLabel','data-dsh-css':样式模块},标签),
            input(框属性),
        )
