'斜杠命令弹出：搜索、分组选项，以及风险确认。卡片贴在输入叠层那条零高度条的上沿'
from pywebbridge.元素 import button,div,元素,input,section,span,sup
from ..ui_基础界面组件 import 图标勾16
from ..ui_基础界面组件 import 摆位规格,摆位样式,新锚名
from ..ui_基础界面组件 import 风险确认
from ..ui_基础界面组件 import 组件
from .弹出层 import 过滤选项,弹出变了
from .选项组 import 分组选项
from .样式_弹出选择视图 import 样式模块,所有样式

__all__=['弹出选择视图','样式模块','所有样式']

设计高度=320


def 键名(事件):
    '从键盘事件取出 key 和是否按着 Shift'
    键=getattr(事件,'key',None)
    移位=getattr(事件,'shiftKey',None) is True
    if isinstance(键,str):
        return 键,移位
    参数=getattr(事件,'args',None)
    if isinstance(参数,dict):
        键=参数.get('key') if isinstance(参数.get('key'),str) else ''
        移位=参数.get('shiftKey') is True
        return 键,移位
    return '',False


class 状态句(div):
    '弹出卡片里的一句状态'
    def __init__(自身,文本):
        super().__init__({'class':'status','data-dsh-css':样式模块},文本)


class 分组节(section):
    '一组选项。哨兵与粘性标题在内部，行由调用方给'
    def __init__(自身,标识,标题文字,*行子):
        super().__init__({
            'role':'group',
            'aria-labelledby':标识,
            'data-menu-group':'',
            'class':'group',
        },
            span({'aria-hidden':'true','data-menu-group-start':'','class':'start'}),
            div({'id':标识,'data-menu-group-heading':'','class':'heading'},标题文字),
            *行子,
        )


class 选项行(元素):
    '一行可选的命令或候选。徽标、说明与当前标记按选项内容决定'
    def __init__(自身,选项,当前,点击回调,停):
        '只记这一行的参数，结构留到构建时算'
        自身.选项=选项
        自身.当前=当前
        自身.点击回调=点击回调
        自身.停=停
        super().__init__({})

    def 构建(自身):
        '徽标、说明与勾选只在有值时才出现，结构在这里算'
        选项=自身.选项
        徽标=选项.get('badge')
        标签子=[span({'class':'labelText','data-dsh-css':样式模块},选项['label'])]
        if 徽标 is not None:
            标签子.append(sup({'class':'badge','data-dsh-css':样式模块},徽标))
        行子=[span({'class':'label','data-dsh-css':样式模块},*标签子)]
        说明=选项.get('detail')
        if 说明 is not None:
            行子.append(span({'class':'detail','data-dsh-css':样式模块},说明))
        if 选项.get('active') is True:
            行子.append(span({'class':'check','data-dsh-css':样式模块},图标勾16({})))
        属性={
            'role':'option',
            'aria-selected':'true' if 自身.当前 else 'false',
            'class':'row rowActive' if 自身.当前 else 'row',
            'data-dsh-css':样式模块,
            '被点击时':自身.点击回调,
            '鼠标进入时':自身.停,
            'data-active':'true' if 自身.当前 else None,
            'aria-label':(选项['label']+' '+徽标) if 徽标 is not None else None,
        }
        return div(属性,*行子)


class 弹出选择视图(组件):
    '斜杠命令弹出：搜索、分组选项，以及风险确认'
    __样式表__=所有样式
    必需份额=('popup',)
    __监听事件__=(弹出变了,)

    def __init__(自身,属性=None,**关键字参数):
        '只存叠层份额与分组标题的序号。锚名一次算定，锚条与卡片写同一个字符串'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.标题序号=0
        自身.锚名=新锚名('命令弹出')

    ################################ 状态 ################################

    def 读态(自身):
        '当前弹出快照。没打开就是 None'
        弹出=自身.属性.get('popup')
        if 弹出 is None:
            return None
        态=弹出.存储.读快照()
        if 态['open'] is not True:
            return None
        return 态

    def 子组件(自身):
        '风险门打开时才有那一张确认框。勾选态进标识，变了就是重建一张'
        态=自身.读态()
        if 态 is None or 态['confirming'] is None:
            return ()
        弹出=自身.属性['popup']
        确认=态['confirming']['confirmation']

        def 认(值):
            '记下风险勾选'
            弹出.acknowledge(值)

        def 取消():
            '回到选项列表'
            弹出.cancelConfirmation()

        def 确定():
            '勾选后结算'
            弹出.confirm()

        标识='确认'+str(态['acknowledged'] is True)
        return ((标识,风险确认,{
            'open':True,
            'title':确认['title'],
            'description':确认['description'],
            'acknowledgeLabel':确认['acknowledgeLabel'],
            'cancelLabel':确认['cancelLabel'],
            'closeLabel':'关闭',
            'confirmLabel':确认['confirmLabel'],
            'acknowledged':态['acknowledged'] is True,
            'onAcknowledgedChange':认,
            'onCancel':取消,
            'onConfirm':确定,
        }),)

    def 渲染(自身):
        '不占布局的外壳。锚条一直留着，卡片按 CSS 锚点浮在锚条上沿'
        态=自身.读态()
        壳={'data-dsh-css':样式模块,'style':'display:contents'}
        锚条=div({'data-dsh-css':样式模块,'aria-hidden':'true'},
            样式={'锚点名称':自身.锚名,'高度':0,'宽度':'100%'})
        if 态 is None:
            return div(壳,锚条)
        if 态['confirming'] is not None:
            return div(壳,锚条,自身.取坑('确认'+str(态['acknowledged'] is True)))
        return div(壳,锚条,自身.计算卡片(态))

    ################################ 列表 ################################

    def 计算卡片(自身,状态):
        '搜索框、状态区与选项列表。位置由锚条给，宽度跟撰写卡一致'
        弹出=自身.属性['popup']
        命令=str(状态.get('command') or '')
        文字=状态['searchLabels'] if isinstance(状态['searchLabels'],dict) else None
        行表=过滤选项(状态['options'],状态['search'],状态['searchMode'])

        def 按键(事件):
            '上下移动，回车和 Tab 选中，Esc 和 Shift+Tab 关闭'
            自身.按键(弹出,事件)

        子=[自身.计算搜索框(状态,文字)]
        状态子=自身.状态子(弹出,状态,行表,文字)
        if 状态子:
            子.append(div({},*状态子))
        if 状态['status']=='ready':
            子.append(div({
                'role':'listbox',
                'class':'viewport',
                'data-dsh-css':样式模块,
                'aria-label':'/'+命令+' 匹配项',
            },*自身.列表子(弹出,状态,行表)))
        卡片样式=摆位样式(摆位规格(锚点侧='top',间隙=4,边距=12,最大高度=设计高度),自身.锚名)
        卡片样式['width']='anchor-size(width)'
        return div({
            'class':'card',
            'data-dsh-css':样式模块,
            'data-menu-material':'translucent',
            'aria-label':'/'+命令+' 选项',
            '键按下时':按键,
        },*子,样式=卡片样式)

    def 计算搜索框(自身,状态,文字):
        '搜索框。值来自快照，输入直接交给控制器'
        占位='搜索…'
        if 文字 is not None and isinstance(文字.get('placeholder'),str):
            占位=文字['placeholder']
        return input({
            'class':'search',
            'type':'text',
            'data-dsh-css':样式模块,
            'aria-label':'筛选选项',
            'value':状态['search'],
            'placeholder':占位,
            'readonly':True if 状态['submitting'] is True else None,
            '输入中时':自身.改搜索,
        })

    def 改搜索(自身,事件):
        '把搜索框里的字交给控制器'
        弹出=自身.属性.get('popup')
        if 弹出 is None:
            return
        弹出.setSearch(事件.target.value)

    def 状态子(自身,弹出,状态,行表,文字):
        '错误、加载中、应用中和空列表'
        子=[]
        if isinstance(状态['error'],str) and 状态['error']!='':
            行子=[span({'class':'errorText','data-dsh-css':样式模块},状态['error'])]
            if 状态['status']=='failed':
                def 点击_重试按钮(事件):
                    '再拉一次失败的选项'
                    弹出.retry()
                行子.append(button({
                    'type':'button',
                    'class':'retry',
                    'data-dsh-css':样式模块,
                    '被点击时':点击_重试按钮,
                },'重试'))
            子.append(div({'class':'error','data-dsh-css':样式模块,'role':'alert'},*行子))
        if 状态['status']=='pending':
            子.append(状态句('正在加载选项…'))
        if 状态['submitting'] is True:
            子.append(状态句('正在应用…'))
        if 状态['status']=='ready' and len(行表)==0:
            if 文字 is None:
                空文='无选项'
            elif len(状态['options'])==0:
                空文=文字['empty']
            else:
                空文=文字['noResults']
            子.append(状态句(空文))
        return 子

    def 列表子(自身,弹出,状态,行表):
        '按过滤顺序画分组和行'
        组表=分组选项(行表)
        高亮=状态['active']
        序号=0
        子=[]
        for 组 in 组表:
            组对象=组['group']
            if 组对象 is None:
                for 选项 in 组['rows']:
                    子.append(自身.画行(弹出,选项,序号,序号==高亮))
                    序号+=1
                continue
            自身.标题序号+=1
            标题标识='命令组标题'+str(自身.标题序号)
            行子=[]
            for 选项 in 组['rows']:
                行子.append(自身.画行(弹出,选项,序号,序号==高亮))
                序号+=1
            子.append(分组节(标题标识,组对象['label'],*行子))
        return 子

    def 画行(自身,弹出,选项,序号,当前):
        '一行：标签、徽标、说明、当前标记'
        def 点击_选项(事件,下标=序号):
            '选中这一行'
            弹出.select(下标)

        def 停(事件,下标=序号):
            '悬停移动高亮'
            弹出.highlight(下标)
        return 选项行(选项,当前,点击_选项,停)

    ################################ 按键 ################################

    def 按键(自身,弹出,事件):
        '左右方向键留给搜索框自己移动光标'
        键,移位=键名(事件)
        态=自身.读态()
        if 态 is None:
            return
        行表=过滤选项(态['options'],态['search'],态['searchMode'])
        if 键=='ArrowDown':
            事件.preventDefault()
            弹出.move(1)
            return
        if 键=='ArrowUp':
            事件.preventDefault()
            弹出.move(-1)
            return
        if 键=='Enter':
            事件.preventDefault()
            弹出.select(态['active'])
            return
        if 键=='Tab':
            if 移位 is not True and (态['status']!='ready' or len(行表)==0):
                return
            事件.preventDefault()
            if 移位:
                弹出.dismiss({'focusComposer':True})
            else:
                弹出.select(态['active'])
            return
        if 键=='Escape':
            事件.preventDefault()
            弹出.dismiss({'focusComposer':True})
