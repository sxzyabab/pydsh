'菜单材质、菜单条目的外部协议与披露行'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import div,span,元素
lazy from ..icons import 具名图标,描边图标集
lazy from ..品牌与图标.图标与画稿 import 材料图标
lazy from ..组件 import 组件
lazy from .浮层 import 锚名工具,摆位规格
lazy from ..样式_菜单表面 import 样式模块,所有样式 as 菜单表面样式表
lazy from ..样式_披露行 import 样式模块 as 披露模块,所有样式 as 披露模块样式表

__all__=[
    '菜单表面','所有样式','样式模块',
    '菜单条目','菜单回调','菜单规格',
    '披露前导','披露条','披露行样式表',
]

所有样式=菜单表面样式表


@数据类(frozen=True)
class 表面规格:
    '一轮表面的只读形状。渲染只读这里'
    子节点:tuple=()
    对齐:str='start'
    锚点侧:str='bottom'
    紧凑:bool=False
    附加类:str|None=None
    角色:str|None=None
    阶段:str|None=None#进场/离场/替换的动画阶段，只认 enter、dismiss、replace
    锚名:str|None=None

    @classmethod
    def 从份额(类,份额:dict)->表面规格:
        '''表面份额只在这里读一次。
        属性不是 dict 时抛 TypeError。
        子缺席或为 None 时是空元组；列表收成元组，单值包成一元组。
        对齐缺席或为 None 时是 start，侧同样时是 bottom。
        紧凑只有 True 才算。
        附加类只有非空字符串才留下。角色缺席或为 None 时没有。
        阶段只认 enter、dismiss、replace，其余一律当没有。
        其余键忽略。
        '''
        if type(份额) is not dict:
            raise TypeError('菜单表面份额必须是 dict')
        原文=份额.get('子')
        if type(原文) in (list,tuple):
            子=tuple(原文)
        elif 原文 is not None:
            子=(原文,)
        else:
            子=()
        对齐='start' if 份额.get('对齐') is None else str(份额['对齐'])
        侧='bottom' if 份额.get('侧') is None else str(份额['侧'])
        附加=份额.get('附加类')
        if type(附加) is not str or 附加=='':
            附加=None
        角色=份额.get('角色')
        if 角色 is not None:
            角色=str(角色)
        阶段=份额.get('阶段')
        if 阶段 not in ('enter','dismiss','replace'):
            阶段=None
        return 类(
            子节点=子,对齐=对齐,锚点侧=侧,紧凑=份额.get('紧凑') is True,
            附加类=附加,角色=角色,阶段=阶段,锚名=份额.get('锚名'),
        )

    def 类名列(自身)->list:
        '紧凑和附加类'
        类列=['surface']
        if 自身.紧凑:
            类列.append('compact')
        if 自身.附加类 is not None:
            类列.append(自身.附加类)
        return 类列

    def 背板类名(自身)->list:
        '背板跟紧凑一起变'
        if 自身.紧凑:
            return ['backing','compact']
        return ['backing']


class 菜单表面(组件):
    '一层菜单材质，锚名由自己造。位置由样式表相对父根算，给了锚名就改走 CSS 锚点'
    __样式表__=菜单表面样式表

    def __init__(自身,属性:dict):
        '记下份额与这一层的锚点名称。背板靠锚名贴在材质根上'
        super().__init__(属性)
        自身.锚名=锚名工具.新锚名('menu')

    def 渲染(自身)->元素:
        '材质层、子内容与背板。背板与材质根并排，阶段要单独写一遍'
        规格=表面规格.从份额(自身.属性)
        节点=[div({'aria-hidden':'true','class':'material','data-dsh-css':样式模块})]
        for 块 in 规格.子节点:
            if 块 != None:
                节点.append(块)
        节点.append(div({
            'aria-hidden':'true',
            'class':规格.背板类名(),
            'data-dsh-css':样式模块,
            'data-menu-phase':规格.阶段,
        }))
        样式={'--dsh-menu-anchor':自身.锚名}
        if 规格.锚名 is not None:
            样式.update(摆位规格(锚点侧=规格.锚点侧,对齐=规格.对齐).定位样式(规格.锚名))
        return div({
            'class':规格.类名列(),
            'data-dsh-css':样式模块,
            'data-menu-material':'translucent',
            'data-anchor-side':规格.锚点侧,
            'data-anchor-align':规格.对齐,
            'role':规格.角色,
            'data-menu-phase':规格.阶段,
        },*节点,样式=样式)


@数据类(frozen=True)
class 菜单条目:
    '归一后的一条。分隔和标题没有子菜单，子菜单缺席是 None'
    种类:str
    标识:object=None
    标签:object=''
    禁用:bool=False
    危险:bool=False
    选中:bool=False
    图标:object=None
    子菜单:tuple|None=None

    def 是分隔(自身)->bool:
        '分隔线不是可点项'
        return 自身.种类=='分隔'

    def 是标题(自身)->bool:
        '分组标题不是可点项'
        return 自身.种类=='标题'

    @staticmethod
    def 份额是分隔(条目:dict)->bool:
        'type==separator。条目为 dict'
        return 条目.get('type')=='separator'

    @staticmethod
    def 份额是标题(条目:dict)->bool:
        'type==label。条目为 dict'
        return 条目.get('type')=='label'


@数据类(frozen=True)
class 菜单回调:
    '业主回调。缺席就是不通知'
    选择:object=None
    关闭:object=None


@数据类(frozen=True)
class 菜单规格:
    '一轮菜单的只读形状。渲染只读这里'
    条目列:tuple=()
    脚条目列:tuple=()
    选中:tuple=()
    锚节点:object=None
    对齐:str='start'
    锚点侧:str='bottom'
    紧凑:bool=False
    打开:bool=False
    附加类:str|None=None
    角色:str='menu'
    回调:菜单回调|None=None
    离开关闭:bool=False

    @classmethod
    def 从份额(类,份额:dict)->菜单规格:
        '''外部协议只在这里读一次。
        属性不是 dict 时抛 TypeError。
        items、footer 缺席或为 None 时是空元组，否则必须是 list 或 tuple。
        selectedId、selectedIds 合并进选中；都缺席就是空元组。
        align 缺席或为 None 时是 start，side 同样时是 bottom。
        open、compact、closeOnPointerLeave 只有 True 才算打开。
        class 只有非空字符串才留下。
        role 缺席或为 None 时是 menu。
        anchor、onSelect、onClose 缺席或为 None 时记为没有。
        页面、window 与其余键忽略。
        '''
        def 收集选中(属性:dict)->tuple:
            'selectedId 与 selectedIds 合成一个元组。缺席或 None 不收入'
            列=[]
            单选=属性.get('selectedId')
            if 单选 is not None:
                列.append(单选)
            多选=属性.get('selectedIds')
            if 多选 is None:
                return tuple(列)
            if type(多选) not in (list,tuple):
                raise TypeError('菜单的 selectedIds 必须是 list 或 tuple')
            return tuple(列)+tuple(多选)

        def 读条目列(原文:object,选中:tuple)->tuple:
            '缺席当成空。不是 list 或 tuple 就抛 TypeError'
            if 原文 is None:
                return ()
            if type(原文) not in (list,tuple):
                raise TypeError('菜单条目必须是 list 或 tuple')
            return tuple(读条目(条目,选中) for 条目 in 原文)

        def 读条目(条目:dict,选中:tuple)->菜单条目:
            '分隔、标题、可点项。子菜单按同一套规则递归'
            if type(条目) is not dict:
                raise TypeError('菜单的每一条必须是 dict')
            标识=条目.get('id')
            if 菜单条目.份额是分隔(条目):
                return 菜单条目(种类='分隔',标识=标识)
            if 菜单条目.份额是标题(条目):
                文=条目.get('text')
                return 菜单条目(种类='标题',标识=标识,标签='' if 文 is None else str(文))
            子菜单=条目.get('submenu')
            标签=条目.get('label')
            return 菜单条目(
                种类='项',
                标识=标识,
                标签='' if 标签 is None else 标签,
                禁用=bool(条目.get('disabled')),
                危险=bool(条目.get('danger')),
                选中=标识 is not None and 标识 in 选中,
                图标=条目.get('icon'),
                子菜单=None if 子菜单 is None else 读条目列(子菜单,选中),
            )

        def 读文本(属性:dict,键:str,缺省:str)->str:
            '键缺席或值是 None 时用缺省，否则转成字符串'
            原文=属性.get(键)
            return 缺省 if 原文 is None else str(原文)

        if type(份额) is not dict:
            raise TypeError('菜单份额必须是 dict')
        选中=收集选中(份额)
        附加=份额.get('class')
        if type(附加) is not str or 附加=='':
            附加=None
        return 类(
            条目列=读条目列(份额.get('items'),选中),
            脚条目列=读条目列(份额.get('footer'),选中),
            选中=选中,
            锚节点=份额.get('anchor'),
            对齐=读文本(份额,'align','start'),
            锚点侧=读文本(份额,'side','bottom'),
            紧凑=份额.get('compact') is True,
            打开=份额.get('open') is True,
            附加类=附加,
            角色=读文本(份额,'role','menu'),
            回调=菜单回调(选择=份额.get('onSelect'),关闭=份额.get('onClose')),
            离开关闭=份额.get('closeOnPointerLeave') is True,
        )


#披露条、披露前导与聊天里的受控披露共用 样式_披露行 那一份带作用域的规则
披露行样式表=披露模块样式表


class 披露内容工具:
    '披露条的子内容收拢'
    @staticmethod
    def 收块(块:object)->list:
        '一块子内容收成描述表。列表逐个展开，空项丢掉'
        if 块 is None:
            return []
        if type(块) in (list,tuple):
            return [项 for 项 in 块 if 项 is not None]
        return [块]


class 披露前导(span):
    '披露头前的图标区块。展开、预览与静息三种形态只差子节点'
    def __init__(自身,展开:bool,预览:bool,图标:object=None,前导类:str|None=None,箭头类:str|None=None,额外属性:dict|None=None):
        '子节点按形态拼好；点击与 aria 经 额外属性 落在根上'
        根类=['leading']
        if 前导类:
            根类.append(前导类)
        根属性={'class':根类,'data-dsh-css':披露模块}
        if 额外属性 is not None:
            根属性.update(额外属性)
        子=[]
        if 展开:
            箭头属性={}
            if 箭头类:
                箭头属性['class']=箭头类
            子.append(具名图标.上chevron14(箭头属性))
        elif 预览:
            #图标缺席时只留悬停折角，不能把 None 当子节点交给桥
            if 图标 is not None:
                子.append(span({'class':['iconIdle'],'data-dsh-css':披露模块},图标))
            悬类=['chevronHover']
            if 箭头类:
                悬类.append(箭头类)
            子.append(描边图标集.下箭头({'class':悬类}))
        elif 图标 is not None:
            子.append(图标)
        super().__init__(根属性,*子)


class 披露条(div):
    '可展的标题行加受控展开体。开合状态由调用方在下一轮重新给出'
    def __init__(自身,标题:str='',打开:bool=False,可展:bool=False,图标:object=None,折叠:object=None,子:object=None,切换:可调用|None=None,附加类:str|None=None,行类:str|None=None,保持折叠:bool=False):
        '可展时整行可点，回调写进属性一次挂好。结构对齐上游：根、头、行、前导、标题'
        标题='' if 标题 is None else str(标题)
        根类=['root']
        if 附加类 is not None:
            根类.append(附加类)
        行类列=['row']
        if 行类 is not None:
            行类列.append(行类)
        行属性={'class':行类列,'data-dsh-css':披露模块,'data-disclosure-row':''}
        if 可展:
            行属性['data-expandable']='true'
            行属性['role']='button'
            行属性['tabIndex']=0
            行属性['aria-expanded']='true' if 打开 else 'false'
            if 切换 is not None:
                def 点击_披露头(事件:JavaScript对象|None=None):
                    '这一轮交给它的那个回调'
                    切换()
                行属性['被点击时']=点击_披露头
        #前导复用 披露前导，展开、预览与静息三种形态都在那一处拼。
        #展开位只在「可展且已展开」时给，不可展的行不会画出朝上的箭头
        图标节点=None
        if 图标 is not None and 图标!='':
            图标节点=材料图标(图标)
        行子=[披露前导(可展 and 打开,可展 and 打开 is False,图标节点,额外属性={'aria-hidden':'true'}),
            span({'class':'title','data-dsh-css':披露模块},标题)]
        子树=[div({'class':'header','data-dsh-css':披露模块,'data-disclosure-header':''},
            div(行属性,*行子))]
        if 打开 is False or 保持折叠:
            子树.extend(披露内容工具.收块(折叠))
        if 打开:
            子树.extend(披露内容工具.收块(子))
        super().__init__({'class':根类,'data-dsh-css':披露模块},*子树)
