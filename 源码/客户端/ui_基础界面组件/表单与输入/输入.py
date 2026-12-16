'单行输入、根即输入框、多行编辑、路径标签与引用方框都在这里。值每轮写进描述，节点随整棵替换。'
from dataclasses import dataclass as 数据类
from collections.abc import Callable as 可调用
from pywebbridge.元素 import div,元素,input,span,text,textarea
from ....工具.工作区路径 import 路径展示拆分
from ..组件 import 组件
from ..品牌与图标 import 引用图标常规
from ..样式_输入 import 样式模块 as 输入样式模块,所有样式 as 输入样式表
from ..样式_内联编辑器 import 样式模块 as 编辑器样式模块,所有样式 as 编辑器样式表
from ..样式_路径标签 import 样式模块 as 路径样式模块,所有样式 as 路径样式表
from ..样式_用户文本 import 样式模块 as 用户文本样式模块,所有样式 as 用户文本样式表

__all__=[
    '受控输入规格','受控输入','交给变更文本',
    '输入行','输入行规格',
    '输入框','输入框规格',
    '内联编辑器','复制反馈毫秒',
    '路径显示','引用方框','引用方框规格',
    '输入样式表','编辑器样式表','路径样式表','用户文本样式表',
]


@数据类(frozen=True)
class 受控输入规格:
    '一个输入这一轮要写进节点的全部属性。值单列，不混在属性里。多行时用 textarea，文本走子节点'
    文本:str=''
    类型:str='text'
    多行:bool=False
    行数:int|None=None
    类名:str='input'
    标识:str|None=None
    占位:str|None=None
    禁用:bool=False
    只读:bool=False
    无障碍名:str|None=None
    描述于:str|None=None
    无效:bool=False
    必填:bool=False
    自动完成:str|None=None
    附加属性:dict|None=None

    def 框属性(自身):
        '这一轮要写进节点的属性。多行没有 type，也没有 value 属性'
        #缺席的可选键不写进节点
        属性={}
        if not 自身.多行:
            属性['type']=自身.类型
            属性['value']=自身.文本
        if 自身.行数 is not None:
            属性['rows']=自身.行数
        if 自身.类名!='':
            属性['class']=自身.类名
        if 自身.标识 is not None:
            属性['id']=自身.标识
        if 自身.占位 is not None:
            属性['placeholder']=自身.占位
        if 自身.禁用:
            属性['disabled']=True
        if 自身.只读:
            属性['readonly']=True
        if 自身.无障碍名 is not None:
            属性['aria-label']=自身.无障碍名
        if 自身.描述于 is not None:
            属性['aria-describedby']=自身.描述于
        if 自身.无效:
            属性['aria-invalid']='true'
        if 自身.必填:
            属性['required']=True
        if 自身.自动完成 is not None:
            属性['autocomplete']=自身.自动完成
        if 自身.附加属性 is not None:
            属性.update(自身.附加属性)
        return 属性


class 受控输入(元素):
    '一个受控输入描述。两个监听随描述一起挂上，都收桥给的事件。根标签随 多行 变'
    def __init__(自身,规格,变更时=None,输入中时=None):
        '只记这一轮的规格与两个回调，不建节点'
        自身.规格=规格
        自身.变更时=变更时
        自身.输入中时=输入中时
        super().__init__({})

    def 构建(自身):
        '桥的 json 与 format 都走这里。单行是 input，多行是 textarea'
        属性=自身.规格.框属性()
        if 自身.变更时 is not None:
            属性['已变更时']=自身.变更时
        if 自身.输入中时 is not None:
            属性['输入中时']=自身.输入中时
        if 自身.规格.多行:
            return textarea(属性,text(自身.规格.文本))
        return input(属性)


def 交给变更文本(回调):
    '把桥给的事件拆成这一轮的文本。调用方只要文字'
    def 交给(事件):
        回调(事件.target.value)
    return 交给


@数据类(frozen=True)
class 输入行规格:
    '一行输入这一轮的当前文本、占位与回调。缺键由从份额收成空或不写。'
    当前文本:object=''
    占位:str=''
    附加类:str|None=None
    变更:可调用|None=None
    无障碍名:str|None=None

    @classmethod
    def 从份额(类,份额):
        '份额只在这里读一次。缺的键按规格上的默认'
        if type(份额) is not dict:
            raise TypeError('输入行份额必须是 dict')
        值=份额.get('value')
        占位=份额.get('placeholder')
        附加类=份额.get('class')
        无障碍名=份额.get('aria-label')
        return 类(
            当前文本='' if 值 is None else 值,
            占位='' if 占位 is None else str(占位),
            附加类=附加类 if type(附加类) is str and 附加类!='' else None,
            变更=份额.get('onInput'),
            无障碍名=None if 无障碍名 is None else str(无障碍名),
        )

    def 行类名(自身):
        '基础类加上调用方给的附加类'
        if 自身.附加类 is None:
            return '输入'
        return '输入 '+自身.附加类


class 输入行(组件):
    '单行输入行：一个包裹装上输入框。值每轮由 渲染 写进描述'
    __样式表__=输入样式表

    def 渲染(自身):
        '这一行。值、占位与无障碍名都直接写进输入框'
        规格=输入行规格.从份额(自身.属性)
        框规格=受控输入规格(
            文本=规格.当前文本,类名='输入框',占位=规格.占位,
            无障碍名=规格.无障碍名,
            附加属性={'data-dsh-css':输入样式模块},
        )
        变更时=None if 规格.变更 is None else 交给变更文本(规格.变更)
        return div({'class':规格.行类名(),'data-dsh-css':输入样式模块},
            受控输入(框规格,变更时))


@数据类(frozen=True)
class 输入框规格:
    '一个根就是 input 的单行框。类名、样式模块与各项开关由调用方整段给出'
    类名:str
    样式标识:str
    当前文本:str
    占位:str|None
    最大长度:int|None
    无障碍名:str|None
    自动聚焦:bool
    禁用:bool
    输入中时:可调用|None
    键按下时:可调用|None
    聚焦时:可调用|None
    附加属性:dict|None=None

    @classmethod
    def 从份额(类,份额):
        '份额只在这里读一次。data-dsh-css 必有；autofocus 才写 data-modal-autofocus，三个事件收桥的事件。'
        if type(份额) is not dict:
            raise TypeError('输入框份额必须是 dict')
        类名=份额.get('class')
        值=份额.get('value')
        占位=份额.get('placeholder')
        无障碍名=份额.get('aria-label')
        附加=份额.get('extra')
        return 类(
            类名='' if 类名 is None else str(类名),
            样式标识=str(份额['data-dsh-css']),
            当前文本='' if 值 is None else str(值),
            占位=None if 占位 is None else str(占位),
            最大长度=份额.get('maxLength'),
            无障碍名=None if 无障碍名 is None else str(无障碍名),
            自动聚焦=份额.get('autofocus') is True,
            禁用=份额.get('disabled') is True,
            输入中时=份额.get('onInput'),
            键按下时=份额.get('onKeyDown'),
            聚焦时=份额.get('onFocus'),
            附加属性=None if type(附加) is not dict else dict(附加),
        )


class 输入框(组件):
    '根就是输入框的单行框。值、限长、禁用与三个事件都直接写进描述'

    def 渲染(自身):
        '输入框是空元素，没有子节点'
        规格=输入框规格.从份额(自身.属性)
        框属性={'type':'text','value':规格.当前文本,'data-dsh-css':规格.样式标识}
        if 规格.类名!='':
            框属性['class']=规格.类名
        if 规格.占位 is not None:
            框属性['placeholder']=规格.占位
        if 规格.最大长度 is not None:
            框属性['maxLength']=规格.最大长度
        if 规格.无障碍名 is not None:
            框属性['aria-label']=规格.无障碍名
        if 规格.自动聚焦:
            框属性['data-modal-autofocus']=''
        if 规格.禁用:
            框属性['disabled']=True
        if 规格.附加属性 is not None:
            框属性.update(规格.附加属性)
        if 规格.输入中时 is not None:
            框属性['输入中时']=规格.输入中时
        if 规格.键按下时 is not None:
            框属性['键按下时']=规格.键按下时
        if 规格.聚焦时 is not None:
            框属性['聚焦时']=规格.聚焦时
        return input(框属性)


class 内联编辑器(组件):
    '多行草稿。值每轮由 渲染 写进描述；回车保存、Escape 取消'
    __样式表__=编辑器样式表
    必需份额=('初值',)

    def 渲染(自身):
        '文本框带上这一轮的初值、行类与两个键处理'
        属性=自身.属性
        附加=属性.get('附加类')
        行类='editor' if 附加 in (None,'') else 'editor '+附加
        标签=属性.get('标签')
        框属性={
            'rows':1,
            'class':行类,
            'data-dsh-css':编辑器样式模块,
            'aria-label':'' if 标签 is None else 标签,
            '输入中时':自身.输入事件,
            '键按下时':自身.按键事件,
        }
        return textarea(框属性,text(属性['初值']))

    def 输入事件(自身,事件):
        '草稿留在文本框里，只把这一轮的文字交给变更回调'
        变更=自身.属性.get('变更')
        if 变更 is not None:
            变更(事件.target.value)

    def 按键事件(自身,事件):
        'Escape 取消，普通回车保存，合成中的回车不动'
        if 事件.key=='Escape':
            取消=自身.属性.get('取消')
            if 取消 is not None:
                取消()
            return
        合成中=事件.isComposing==True or 事件.keyCode==229
        if 事件.key!='Enter' or 事件.shiftKey==True or 合成中:
            return
        事件.preventDefault()
        保存=自身.属性.get('保存')
        if 保存 is not None:
            保存()


复制反馈毫秒=1000#成功后的提示状态留在各组件实例上

class 路径显示(span):
    '单行路径。目录可省略号收缩，文件名整段保留'
    def __init__(自身,路径,附加类=None,额外属性=None):
        '父组件随整棵树一次建成，这里不建节点也不读页面'
        文本='' if 路径 is None else str(路径)
        拆=路径展示拆分(文本)
        子=[]
        if 拆['directory']!='':
            子.append(span({'class':'directory','data-dsh-css':路径样式模块},拆['directory']))
        子.append(span({'class':'name','data-dsh-css':路径样式模块},拆['name']))
        属性={
            'class':'path' if 附加类 in (None,'') else 'path '+附加类,
            'data-dsh-css':路径样式模块,
            'title':文本,
            'data-path-label':'',
        }
        if 额外属性 is not None:
            属性.update(额外属性)
        super().__init__(属性,span({'class':'text','data-dsh-css':路径样式模块},*子))


斜杠外观=('skill','command')
图标外观=('session','file','folder')


@数据类(frozen=True)
class 引用方框规格:
    '一段引用的外观与文字。没给 onActivate 时不可点。'
    外观:str=''
    标签:str=''
    标题:str=''
    激活:可调用|None=None

    @classmethod
    def 从份额(类,份额):
        '份额只在这里读一次。缺的键按规格上的默认'
        if type(份额) is not dict:
            raise TypeError('引用方框份额必须是 dict')
        外观=份额.get('appearance')
        标签=份额.get('label')
        标题=份额.get('title')
        return 类(
            外观='' if 外观 is None else str(外观),
            标签='' if 标签 is None else str(标签),
            标题='' if 标题 is None else str(标题),
            激活=份额.get('onActivate'),
        )

    def 是斜杠(自身):
        '技能与命令不带图标'
        return 自身.外观 in 斜杠外观

    def 根类名(自身):
        '斜杠一种类名，可点的再加一个'
        if 自身.是斜杠():
            类名='refChip slashChip'
        else:
            类名='refChip'
        if 自身.激活 is not None:
            类名=类名+' fileMention'
        return 类名


class 引用方框(组件):
    '正文里的一段引用。没给回调就只是蓝字，给了就能点开。外观决定带不带图标'
    __样式表__=用户文本样式表

    def 渲染(自身):
        '图标在前，标签文字在后。可点的补上按钮语义与点击'
        规格=引用方框规格.从份额(自身.属性)
        属性={
            'class':规格.根类名(),
            'data-dsh-css':用户文本样式模块,
            'data-ref-chip':规格.外观,
            'title':规格.标题,
            'role':'button',
        }
        if 规格.激活 is None:
            属性['aria-disabled']='true'
        else:
            属性['tabIndex']=0
            属性['被点击时']=自身.点击_引用方框
        子节点=[]
        if not 规格.是斜杠() and 规格.外观 in 图标外观:
            子节点.append(引用图标常规({
                'kind':规格.外观,'size':16,
                'class':'refIcon','data-dsh-css':用户文本样式模块,
            }))
        子节点.append(span({'data-ref-label':''},规格.标签))
        return span(属性,*子节点)

    def 点击_引用方框(自身,事件):
        '连点或选中文字时不激活。选区从事件所属窗口读，不把窗口留在实例上'
        if 事件.detail>1:
            return
        if 事件.detail!=0:
            视窗=事件.view
            if 视窗 != None:
                选区=视窗.getSelection()
                if 选区 != None and 选区.isCollapsed is False:
                    return
        回调=引用方框规格.从份额(自身.属性).激活
        if 回调 is not None:
            回调()
