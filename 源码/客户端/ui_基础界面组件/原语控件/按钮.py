'按钮与标签类原语：按钮、图标按钮、命令文本、标签与胶囊。描述版交出描述，受控版交出整棵，规则只写在规格里'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import button,div,span,text,元素
lazy from ..icons import 图标
lazy from ..组件 import 组件
lazy from ..品牌与图标.图标与画稿 import 材料图标
lazy from ..样式_按钮 import 样式模块,所有样式
lazy from ..样式_命令文本 import 样式模块 as 命令文本样式模块,所有样式 as 命令文本所有样式
lazy from ..样式_标签 import 样式模块 as 标签样式模块,所有样式 as 标签所有样式
lazy from ..样式_胶囊 import 样式模块 as 胶囊样式模块,所有样式 as 胶囊所有样式

__all__=[
    '按钮','受控按钮','按钮规格','图标按钮','图标按钮规格',
    '视觉变体表','按钮尺寸表','所有样式',
    '命令文字','命令文本样式模块','命令文本所有样式',
    '只读标签','标签样式模块','标签所有样式',
    '胶囊标记','胶囊样式模块','胶囊所有样式',
]

视觉变体表=('primary','ghost','outline','toolbar')
按钮尺寸表=('md','sm')

#份额里属于按钮契约的键。其余键当节点属性透传
已知键=(
    'children','variant','size','disabled','class','icon','aria-label',
    'onClick','parent','window','页面','渲染会话',
)

@dataclass(frozen=True)
class 按钮规格:
    '一颗按钮这一轮要显示的全部东西。变体与尺寸的合法值在这里收敛，调用方不必自己判'
    子节点:object=None
    变体:str='ghost'
    尺寸:str='md'
    禁用:bool=False
    附加类:str|None=None
    图标:object=None
    无障碍名:str|None=None
    按下:可调用|None=None
    额外属性:dict|None=None

    @classmethod
    def 从份额(类,份额:dict)->按钮规格:
        '从受控式组件的份额读出规格。只产出一份规则，不再另写一套默认值'
        额外={}
        for 键,值 in 份额.items():
            if 键 not in 已知键 and 值 != None:
                额外[键]=值
        return 类(
            子节点=份额.get('children'),
            变体=份额.get('variant','ghost'),
            尺寸=份额.get('size','md'),
            禁用=bool(份额.get('disabled')),
            附加类=份额.get('class'),
            图标=份额.get('icon'),
            无障碍名=份额.get('aria-label'),
            按下=份额.get('onClick'),
            额外属性=额外 or None,
        )

    def 合类名(自身)->str:
        '变体与尺寸不在表里就回落到默认，再拼附加类'
        变体=自身.变体 if 自身.变体 in 视觉变体表 else 'ghost'
        尺寸=自身.尺寸 if 自身.尺寸 in 按钮尺寸表 else 'md'
        类串='按钮 '+变体+' '+尺寸
        if 自身.附加类:
            类串=类串+' '+自身.附加类
        return 类串

    def 合属性(自身,点击回调:可调用|None)->dict:
        '根属性。根一律是 button，type 与 disabled 一律照写'
        属性表={'class':自身.合类名(),'data-dsh-css':样式模块}
        if 自身.无障碍名 is not None:
            属性表['aria-label']=str(自身.无障碍名)
        if 自身.额外属性 is not None:
            属性表.update(自身.额外属性)
        属性表['type']='button'
        if 自身.禁用:
            属性表['disabled']=True
        if 点击回调 is not None:
            属性表['被点击时']=点击回调
        return 属性表


class 按钮(元素):
    '描述树里的按钮。根是 button，不必再经创建元素。'
    def __init__(自身,子节点:object=None,变体:str='ghost',尺寸:str='md',禁用:bool=False,附加类:str|None=None,
                图标:object=None,无障碍名:str|None=None,按下:可调用|None=None,额外属性:dict|None=None):
        '只记这一轮的规格，不建节点'
        自身.规格=按钮规格(
            子节点=子节点,变体=变体,尺寸=尺寸,禁用=禁用,附加类=附加类,
            图标=图标,无障碍名=无障碍名,按下=按下,额外属性=额外属性,
        )
        super().__init__({})

    @classmethod
    def 从规格(类,规格:按钮规格)->按钮:
        '已经归一过的规格直接交进来，不再过一遍份额'
        自身=类()
        自身.规格=规格
        return 自身

    def 计算子列(自身)->list:
        '图标在前，文字在后。字符串一律包成文本节点，不交给建节点入口按 html 解释'
        规格=自身.规格
        列=[]
        if 规格.图标 is not None:
            if type(规格.图标) is str:
                列.append(材料图标(规格.图标,样式模块=样式模块))
            else:
                列.append(规格.图标)
        if 规格.子节点 is None:
            return 列
        if type(规格.子节点) is str:
            列.append(span({'data-槽':'文字'},规格.子节点))
            return 列
        if type(规格.子节点) in (list,tuple):
            for 项 in 规格.子节点:
                if 项 is None:
                    continue
                列.append(text(项) if type(项) is str else 项)
            return 列
        列.append(规格.子节点)
        return 列

    def 构建(自身)->元素:
        '桥的 json 与 format 都走这里'
        规格=自身.规格
        点击回调=None
        if 规格.按下 is not None:
            def 点击_按钮(_事件:JavaScript对象|None=None):
                '禁用的按钮不响应。桥把事件一并交来，闭包只收自己的参数'
                if 规格.禁用:
                    return
                规格.按下()
            点击回调=点击_按钮
        return button(规格.合属性(点击回调),*自身.计算子列())

class 受控按钮(组件):
    '每次事件后整棵重交的一颗按钮。规则与 按钮 共用一份规格'
    __样式表__=所有样式

    def 渲染(自身)->元素:
        '整棵按钮。禁用与回调都按这一轮的份额算'
        return 按钮.从规格(按钮规格.从份额(自身.属性))

@dataclass(frozen=True)
class 图标按钮规格:
    '只有图标的一颗按钮。类名整段由调用方给，图标按名字从图标表取'
    图标名:str
    边长:int|None
    按钮类:str
    样式标识:str
    无障碍名:str|None
    额外属性:dict|None
    点击回调:可调用|None

    @classmethod
    def 从份额(类,份额:dict)->图标按钮规格:
        '份额只在这里读一次。name 与 data-dsh-css 必有；size 空则走图标表默认。'
        if type(份额) is not dict:
            raise TypeError('图标按钮份额必须是 dict')
        边长=份额.get('size')
        按钮类=份额.get('class')
        无障碍名=份额.get('aria-label')
        额外=份额.get('extra')
        return 类(
            图标名=str(份额['name']),
            边长=边长,
            按钮类='iconButton' if 按钮类 is None else str(按钮类),
            样式标识=str(份额['data-dsh-css']),
            无障碍名=None if 无障碍名 is None else str(无障碍名),
            额外属性=dict(额外) if type(额外) is dict else None,
            点击回调=份额.get('onClick'),
        )

    def 合属性(自身)->dict:
        '这一轮的根属性与图标属性。点击回调由组件在渲染时接上'
        属性={'type':'button','class':自身.按钮类,'data-dsh-css':自身.样式标识}
        if 自身.无障碍名 is not None:
            属性['aria-label']=自身.无障碍名
        if 自身.额外属性 is not None:
            属性.update(自身.额外属性)
        return 属性

class 图标按钮(组件):
    '只有图标的按钮。份额每轮读一次，点击交给这一轮的那一份'
    def 渲染(自身)->元素:
        '整颗按钮，图标随份额重画'
        规格=图标按钮规格.从份额(自身.属性)
        属性=规格.合属性()
        if 规格.点击回调 is not None:
            def 点击_图标按钮(_事件:JavaScript对象|None=None):
                '桥把事件一并交来，回调只收自己的参数'
                规格.点击回调()
            属性['被点击时']=点击_图标按钮
        尺寸属性=None if 规格.边长 is None else {'size':规格.边长}
        return button(属性,图标(规格.图标名,尺寸属性))

class 命令文字(span):
    '命令横向滚动区。放得下时同样留 Tab 停点，与上游一致'
    def __init__(自身,文本:str|None=None,无障碍名:str|None=None,附加类:str|None=None):
        文本='' if 文本 is None else str(文本)
        无障碍名='' if 无障碍名 is None else str(无障碍名)
        类名='text' if 附加类 is None else 'text '+附加类
        super().__init__({
            'class':类名,
            'data-dsh-css':命令文本样式模块,
            'data-command-text':'',
            'role':'group',
            'aria-label':无障碍名,
            'tabIndex':0,
        },文本)

class 只读标签(span):
    '只读胶囊。语气决定调色，自己不带文字'
    __样式表__=标签所有样式

    def __init__(自身,语气:str|None=None,子:object=None,类名:str|None=None):
        '子节点是文字或元素描述，原样交出去'
        节点=[] if 子 is None else (子 if type(子) in (list,tuple) else [子])
        类串='tag'
        if type(类名) is str and 类名!='':
            类串=类串+' '+类名
        super().__init__({
            'class':类串,
            'data-tone':'outline' if 语气 is None else 语气,
            'data-dsh-css':标签样式模块,
        },*节点)

class 胶囊标记(元素):
    '标签块。可点的纯文字出 button，纯文字出 span，复合内容出 div'
    def __init__(自身,子节点:object=None,选中:bool=False,附加类:str|None=None,点击回调:可调用|None=None,额外属性:dict|None=None):
        自身.子节点参数=子节点
        自身.选中参数=选中
        自身.附加类参数=附加类
        自身.点击回调参数=点击回调
        自身.额外属性参数=额外属性
        super().__init__({})

    def 构建(自身)->元素:
        '桥的 json 与 format 都走这里。点击回调存在时挂监听'
        子节点=自身.子节点参数
        类串='胶囊'+(' 选中' if 自身.选中参数 else '')
        if 自身.附加类参数 is not None:
            类串=类串+' '+自身.附加类参数
        if type(子节点) is str:
            文字=子节点
        elif type(子节点) in (list,tuple) and all(type(条目) is str for 条目 in 子节点):
            文字=''.join(子节点)
        else:
            文字=None
        子节点列=[] if 子节点 is None else (list(子节点) if type(子节点) in (list,tuple) else [子节点])
        属性={'class':类串,'data-dsh-css':胶囊样式模块}
        if 自身.额外属性参数 is not None:
            属性.update(自身.额外属性参数)#调用方要的 aria-* 在这里一次写进描述
        if 自身.点击回调参数 is not None:
            def 点击_胶囊(事件:JavaScript对象|None=None):
                '桥把事件一并交来，回调只收自己的参数'
                自身.点击回调参数()
            属性['被点击时']=点击_胶囊#建树同一次 RPC 里挂上监听
            if type(文字) is str or 子节点 is None:
                属性['type']='button'
                return button(属性,'' if 文字 is None else 文字)
            return div(属性,*子节点列)
        if type(文字) is str or 子节点 is None:
            return span(属性,'' if 文字 is None else 文字)
        return div(属性,*子节点列)
