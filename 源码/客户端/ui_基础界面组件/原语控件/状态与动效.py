'状态与动效原语：状态点、文字闪烁、开关、复选框与快捷键。描述版交出描述，受控版交出整棵，规则只写在规格里'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from enum import StrEnum
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import button,input,kbd,label,span,元素
lazy from ..icons import circle,g,svg,描边图标集
lazy from ..组件 import 组件
lazy from ..样式_状态点 import 样式模块 as 状态点样式模块,所有样式 as 状态点所有样式
lazy from ..样式_文字闪烁 import 样式模块 as 文字闪烁样式模块,所有样式 as 文字闪烁所有样式
lazy from ..样式_开关 import 样式模块 as 开关样式模块,所有样式 as 开关所有样式
lazy from ..样式_复选框 import 样式模块 as 复选框样式模块,所有样式 as 复选框所有样式
lazy from ..样式_快捷键 import 样式模块 as 快捷键样式模块,所有样式 as 快捷键所有样式

__all__=[
    '状态点','状态点标记','状态点状态','状态点样式模块','状态点所有样式',
    '文字闪烁','闪烁文字','文字闪烁样式模块','文字闪烁所有样式',
    '开关标记','开关','开关规格','开关样式模块','开关所有样式',
    '复选框标记','复选框样式模块','复选框所有样式',
    '快捷键组','快捷键样式模块','快捷键所有样式',
]

class 状态点状态(StrEnum):
    '状态点的闭集。成员值就是线协议字符串'
    完成='done'
    警告='warning'
    进行中='ongoing'
    失败='error'
    空闲='idle'

#份额里属于状态点契约或渲染器的键。其余键当节点属性透传
已知键=('state','appearance','size','class','window','页面','渲染会话')

@数据类(frozen=True)
class 状态点规格:
    '这一轮的状态点。size 缺席时转圈 14、其余 10，未知键进额外属性。'
    状态:状态点状态=状态点状态.完成
    外观:str='dot'
    边长:int=10
    附加类:str|None=None
    额外属性:dict|None=None

    @classmethod
    def 从份额(类,份额:dict)->状态点规格:
        '份额只在这里归一一次。缺的键用规格上的默认，未知枚举抛 ValueError'
        状态原文=份额.get('state')
        if 状态原文 is None:
            状态原文='done'
        try:
            状态=状态点状态(状态原文)
        except (ValueError,TypeError):#非字符串与未知值都按未知状态报
            raise ValueError(f'未知状态:{状态原文}') from None
        外观=份额.get('appearance')
        if 外观 is None:
            外观='dot'
        if 外观 not in ('dot','step'):
            raise ValueError(f'未知外观:{外观}')
        边长=份额.get('size')
        if 边长 is None:
            边长=14 if 状态=='ongoing' else 10
        额外={键:值 for 键,值 in 份额.items() if 键 not in 已知键 and 值 is not None}
        return 类(状态=状态,外观=外观,边长=边长,
            附加类=份额.get('class'),额外属性=额外 or None)

    def 合类名(自身)->str:
        '点和步的外壳留状态类，不把外观再写进类名。转圈用转，根已经是 svg'
        if 自身.状态=='ongoing':
            类串='状态点 转'
        else:
            类串='状态点 '+自身.状态
        if type(自身.附加类) is str and 自身.附加类!='':
            类串=类串+' '+自身.附加类
        return 类串

    def 合根属性(自身)->dict:
        '根是 svg 或 span：尺寸与无障碍写在根上，转圈的视框归内层 svg'
        进行中=自身.状态=='ongoing'
        return {
            'class':自身.合类名(),'data-dsh-css':状态点样式模块,
            **(自身.额外属性 or {}),
            'data-state':'ongoing' if 进行中 else None,
            'aria-hidden':'true' if 进行中 else None,
        }


class 转圈图形(svg):
    '进行中的转轨与转弧。视框与尺寸随边长走'
    def __init__(自身,边长:int):
        super().__init__({
            'width':str(边长),'height':str(边长),
            'viewBox':'0 0 24 24','aria-hidden':'true',
            'data-dsh-css':状态点样式模块,
        },
            g({'class':'转运动','data-dsh-css':状态点样式模块},
                circle({'class':'转轨','data-dsh-css':状态点样式模块,
                    'cx':'12','cy':'12','r':'9.5'}),
                circle({'class':'转弧','data-dsh-css':状态点样式模块,
                    'cx':'12','cy':'12','r':'9.5'})))


class 圆点图形(span):
    '完成、警告、失败与空闲那颗点，或一步的步进圈'
    def __init__(自身,外观:str,状态:状态点状态,边长:int):
        super().__init__({'class':'状态点 '+('步' if 外观=='step' else '点'),
            'data-dsh-css':状态点样式模块,'data-state':状态,
            'aria-hidden':'true'},样式={'width':str(边长)+'px','height':str(边长)+'px'})

class 状态点标记(元素):
    '一枚状态点。转圈出 svg，点和步出 span'
    def __init__(自身,状态:状态点状态|str=状态点状态.完成,外观:str='dot',边长:int|None=None,附加类:str|None=None,额外属性:dict|None=None):
        '只记这一轮的规格，不建节点。未知状态或外观在这里抛'
        份额={}
        if 状态 != None:
            份额['state']=状态
        if 外观 != None:
            份额['appearance']=外观
        if 边长 != None:
            份额['size']=边长
        if 附加类 != None:
            份额['class']=附加类
        规格=状态点规格.从份额(份额)
        if 额外属性 != None:
            #调用方给的是已经拆好的节点属性，不再当份额键滤一遍
            规格=替换(规格,额外属性=额外属性)
        自身.规格=规格
        super().__init__({})

    @classmethod
    def 从规格(类,规格:状态点规格)->状态点标记:
        '已经归一过的规格直接交进来，不再过一遍份额'
        自身=类()
        自身.规格=规格
        return 自身

    def 构建(自身)->元素:
        '桥的 json 与 format 都走这里。转圈的根是 svg，点和步的根是 span'
        规格=自身.规格
        if 规格.状态=='ongoing':
            return svg(规格.合根属性(),转圈图形(规格.边长))
        return span(规格.合根属性(),圆点图形(规格.外观,规格.状态,规格.边长))

class 状态点(组件):
    '受控状态点。每次刷新交一枚新状态点，状态翻转不影响别人'
    __样式表__=状态点所有样式

    def 渲染(自身)->元素:
        '整枚状态点'
        return 状态点标记.从规格(状态点规格.从份额(自身.属性))

@数据类(frozen=True)
class 闪烁规格:
    '一轮闪烁的子节点、活动态和两层类名。'
    子节点:object=None
    活动:bool=False
    附加类:str|None=None
    内容附加类:str|None=None

    @classmethod
    def 从份额(类,份额:dict)->闪烁规格:
        '外部槽位只在这里读一次。缺的键用规格字段默认值'
        return 类(
            子节点=份额.get('children',类.子节点),
            活动=份额.get('active',类.活动),
            附加类=份额.get('class',类.附加类),
            内容附加类=份额.get('contentClassName',类.内容附加类),
        )

    def 合闪烁类名(自身)->str:
        '外壳类。附加类接在 root 后面，缺席或空串不加'
        if type(自身.附加类) is str and 自身.附加类!='':
            return 'root '+自身.附加类
        return 'root'

    def 合内容类名(自身)->str:
        '正文类。内容附加类接在 content 后面，缺席或空串不加'
        if type(自身.内容附加类) is str and 自身.内容附加类!='':
            return 'content '+自身.内容附加类
        return 'content'


class 闪烁正文(span):
    '正文那一层。字符串包成 text，列表展开，其余原样'
    def __init__(自身,规格:闪烁规格):
        正文类=规格.合内容类名()
        正文属性={'class':正文类,'data-dsh-css':文字闪烁样式模块}
        文字属性={'class':'text','data-dsh-css':文字闪烁样式模块}
        if type(规格.子节点) is str:
            super().__init__(正文属性,span(文字属性,规格.子节点))
            return
        if 规格.子节点 is None:
            super().__init__(正文属性)
            return
        if type(规格.子节点) in (list,tuple):
            super().__init__(正文属性,*规格.子节点)
            return
        super().__init__(正文属性,规格.子节点)


class 闪烁高光(span):
    '高光文字由 ::after 读 data-shimmer-text。'
    def __init__(自身,规格:闪烁规格):
        '只有纯文字才建这一层，调用方已按类型判过'
        正文类=规格.合内容类名()
        亮属性={'class':正文类+' highlight','data-dsh-css':文字闪烁样式模块}
        文字属性={'class':'text','data-dsh-css':文字闪烁样式模块,'data-shimmer-text':规格.子节点}
        扫=span({'class':'sweep','data-dsh-css':文字闪烁样式模块},span(亮属性,span(文字属性)))
        super().__init__({'class':'decoration','data-dsh-css':文字闪烁样式模块,
            'aria-hidden':'true','inert':''},扫)

class 闪烁文字(元素):
    '活动时在文字上扫一层高光'
    def __init__(自身,子节点:object=None,活动:bool=False,附加类:str|None=None,内容附加类:str|None=None):
        '可选参数即规格字段，默认与槽位缺席相同'
        自身.规格=闪烁规格(子节点=子节点,活动=活动,附加类=附加类,内容附加类=内容附加类)
        super().__init__({})

    @classmethod
    def 从规格(类,规格:闪烁规格)->闪烁文字:
        '已经归一过的规格直接交进来，不再过一遍份额'
        自身=类()
        自身.规格=规格
        return 自身

    def 构建(自身)->元素:
        '桥的 json 与 format 都走这里。活动且正文是纯文字时，在正文之后叠一层高光'
        规格=自身.规格
        根属性={'class':规格.合闪烁类名(),'data-dsh-css':文字闪烁样式模块}
        if 规格.活动:
            根属性['data-shimmer']='true'
        子表=[闪烁正文(规格)]
        if 规格.活动 and type(规格.子节点) is str:
            子表.append(闪烁高光(规格))
        return span(根属性,*子表)

class 文字闪烁(组件):
    '受控文字闪烁。每次刷新换掉整棵'
    __样式表__=文字闪烁所有样式

    def 渲染(自身)->元素:
        '整棵闪烁文字'
        return 闪烁文字.从规格(闪烁规格.从份额(自身.属性))

@数据类(frozen=True)
class 开关规格:
    '一颗开关这一轮要显示的全部东西'
    选中:bool=False
    禁用:bool=False
    标签:str=''
    题文:str|None=None
    附加类:str|None=None
    变更:可调用|None=None
    描述于:str|None=None
    自动聚焦:bool=False

    @classmethod
    def 从份额(类,份额:dict)->开关规格:
        '从受控式组件的份额读出规格'
        return 类(
            选中=bool(份额.get('checked')),
            禁用=bool(份额.get('disabled')),
            标签=份额.get('label',''),
            题文=份额.get('title'),
            附加类=份额.get('class'),
            变更=份额.get('onChange'),
            描述于=份额.get('describedBy'),
            自动聚焦=bool(份额.get('autoFocus')),
        )

    def 合类名(自身)->str:
        '基础类加附加类'
        return 'switch' if not 自身.附加类 else 'switch '+自身.附加类

    def 合属性(自身,点下:可调用|None)->dict:
        '根属性。选中态写进 aria-checked，禁用写进 disabled'
        属性表={
            'type':'button',
            'role':'switch',
            'aria-checked':'true' if 自身.选中 else 'false',
            'aria-label':自身.标签,
            'class':自身.合类名(),
            'data-dsh-css':开关样式模块,
        }
        if 自身.禁用:
            属性表['disabled']=True
        if 自身.题文 is not None:
            属性表['title']=自身.题文
        if 自身.描述于 is not None:
            属性表['aria-describedby']=自身.描述于
        if 自身.自动聚焦:
            属性表['autoFocus']=True
        if 点下 is not None:
            属性表['被点击时']=点下
        return 属性表


class 开关标记(元素):
    '一颗开关描述。下一次点击要的态由调用方按当前选中态取反'
    def __init__(自身,选中:bool=False,禁用:bool=False,标签:str='',题文:str|None=None,附加类:str|None=None,变更:可调用|None=None):
        自身.规格=开关规格(
            选中=选中,禁用=禁用,标签=标签,题文=题文,附加类=附加类,变更=变更,
        )
        super().__init__({})

    @classmethod
    def 从规格(类,规格:开关规格)->开关标记:
        '已经归一过的规格直接交进来，不再过一遍份额'
        自身=类()
        自身.规格=规格
        return 自身

    def 构建(自身)->元素:
        '桥的 json 与 format 都走这里。滑块由样式表画，节点里只有那一层'
        规格=自身.规格
        点下=None
        if 规格.变更 is not None:
            def 点击_开关(_事件:JavaScript对象|None=None):
                '下一次点击要的态是这一刻选中态的反面。桥把事件一并交来，闭包只收自己的参数'
                规格.变更(not 规格.选中)
            点下=点击_开关
        return button(规格.合属性(点下),span({'class':'thumb','data-dsh-css':开关样式模块}))

class 开关(组件):
    '受控开关。规则与 开关标记 共用一份规格，点击回调按这一轮的选中态取反'
    __样式表__=开关所有样式

    def 渲染(自身)->元素:
        '整颗开关'
        return 开关标记.从规格(开关规格.从份额(自身.属性))

class 复选框标记(label):
    '带可见标签的原生复选框。框是自绘的，勾由样式表按 :checked 切换'
    def __init__(自身,标签:str='',勾选:bool=False,禁用:bool=False,题文:str|None=None,附加类:str|None=None,变更:可调用|None=None,模态自动聚焦:bool=False):
        '勾选态由调用方在下一轮重新给出'
        类名='checkbox' if 附加类 is None else 'checkbox '+附加类
        根属性={'class':类名,'data-dsh-css':复选框样式模块}
        if 题文 is not None:
            根属性['title']=str(题文)
        框属性={'type':'checkbox','data-槽':'框'}
        if 勾选:
            框属性['checked']=True
        if 禁用:
            框属性['disabled']=True
        if 模态自动聚焦:
            框属性['data-modal-autofocus']=''
        if 变更 is not None:
            def 变了(事件:JavaScript对象|None=None):
                '把页面上的勾选态交给这一轮的回调。事件由桥传入'
                变更(事件.target.checked)
            框属性['已变更时']=变了#建树同一次 RPC 里挂上监听
        字='' if 标签 is None else str(标签)
        super().__init__(根属性,
            span({'class':'control','data-dsh-css':复选框样式模块},
                input(框属性),
                span({'class':'mark','data-dsh-css':复选框样式模块,'aria-hidden':'true'},
                    描边图标集.勾描边({'size':12})),
                span({'class':'dash','data-dsh-css':复选框样式模块,'aria-hidden':'true'}),
            ),
            span({},字))

class 快捷键组(span):
    '一串键帽。含加号时并成一组'
    def __init__(自身,键列:list|tuple|None=None,变体:str='plain',附加类:str|None=None):
        '键列缺席时画空组'
        键表=list(键列) if 键列 is not None else []
        类名=['keys']
        if 变体=='tooltip':
            类名.append('tooltip')
        含加=False
        for 键 in 键表:
            if 键=='+':
                含加=True
        if 变体=='tooltip' and 含加:
            类名.append('joined')
        if 附加类 is not None:
            类名.append(附加类)
        帽列=[]
        for 键 in 键表:
            帽类='separator' if 键=='+' else 'key'
            帽列.append(kbd({'class':帽类,'data-dsh-css':快捷键样式模块},str(键)))
        super().__init__({'class':' '.join(类名),'data-dsh-css':快捷键样式模块},*帽列)
