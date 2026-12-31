'撰写区里的一次审批：理由、可选详情、拒绝和允许一次'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,text
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式#拒绝与允许
lazy from ..ui_基础界面组件 import 状态点标记,状态点所有样式 as 状态点样式#等待或进行中
lazy from ..ui_基础界面组件 import 组件
lazy from ...交互.用户审批 import 审批结果#封闭词表由审批服务拥有，本包不另造一份
lazy from .异常 import 审批错误
lazy from .样式_审批面板 import 样式模块,所有样式 as 审批样式
lazy from .约定 import 待决审批

__all__=['审批面板','详情槽','样式模块','所有样式']

详情槽='conversation.approval.detail'#按调用关联的详情子槽
所有样式=(*审批样式,*按钮样式,*状态点样式)

输入框选择器='input, textarea, select, [contenteditable="true"], [contenteditable=""]'#不接管的输入
按钮选择器='button, a[href], [role="button"]'#Enter 留给控件自己

放行词,拒绝词=审批结果[:2]#词表前两项依次是放行与拒绝，卡片只发这两个


@数据类(frozen=True)
class 作答态:
    '一条审批上的作答进度。换审批就是换一份，上一条的已答带不过来'
    审批键:str|None=None
    已答:bool=False

    def 换成(自身,审批键:str|None)->作答态:
        '对齐到这一条审批。同一条原样交回，换了一条就回到未答'
        if 审批键==自身.审批键:
            return 自身
        return 作答态(审批键=审批键)

    def 已答后(自身)->作答态:
        '这一条已经交过决定，两个按钮都要禁用'
        return 作答态(审批键=自身.审批键,已答=True)

    def 退回未答(自身)->作答态:
        '这一次没交成，按钮要能再点'
        return 作答态(审批键=自身.审批键)


class 审批面板(组件):
    '一条待处理审批。撰写链按登记复用同一实例，换审批只换份额'
    __样式表__=所有样式
    需要页面能力=True#按下键要读页面焦点元素
    必需份额=('matched','renderSlot')

    def __init__(自身,属性:dict):
        '作答进度先空着，第一条审批对齐时再落键'
        super().__init__(属性)
        自身.作答=作答态()
        自身.活跃=True#卸下后不再写页面

    def 当前审批(自身)->待决审批:
        '撰写链这一轮选中的那一条待决审批'
        return 自身.属性['matched']

    def 对齐审批(自身)->待决审批:
        '把作答进度对齐到这一轮的审批，顺带交回那一条'
        待=自身.当前审批()
        自身.作答=自身.作答.换成(待.key)
        return 待

    def 渲染(自身)->object:
        '等待条、标题、详情与两个动作。根是整张卡片'
        待=自身.对齐审批()
        呈现=待.呈现
        已答=自身.作答.已答

        #标题行，以及按调用关联的详情槽
        体子=[div({'class':'headline','data-dsh-css':样式模块},text(呈现.标题文()))]
        if 呈现.调用标识 is not None:
            详情=自身.属性['renderSlot'](详情槽,{'callId':呈现.调用标识})#详情槽按调用认这一条
            if 详情 is not None:
                体子.append(div({'class':'command','data-dsh-css':样式模块},详情))

        #等待条与可滚动正文
        态='ongoing' if 已答 else 'warning'
        条=div({'class':'strip','data-dsh-css':样式模块},状态点标记(状态=态),'等待审批')
        体=div({
            'class':'body',
            'data-dsh-css':样式模块,
            'data-approval-scroll':'',
            'role':'group',
            'aria-label':'审批详情',
            'tabIndex':0,
        },*体子)

        #两个决定按钮，已答后一起禁用
        动作=div({'class':'actionRow','data-dsh-css':样式模块},
            按钮('拒绝',变体='outline',附加类='reject',禁用=已答,按下=自身.点击_拒绝按钮),
            按钮('允许一次',变体='primary',禁用=已答,按下=自身.点击_允许按钮))

        return div({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-approval-key':待.key,
            'aria-busy':'true' if 已答 else 'false',
            '键按下时':自身.按下键,
        },div({'class':'card','data-dsh-css':样式模块},条,体,动作))

    def 提交(自身,结果:str):
        '''同一条只结算一次。先禁用按钮再交决定，交出去就不再有第二次。

        域拆除会从另一个线程把同一条审批委托出去；那之后这里再交决定，
        待决审批会以已结算拒绝。卡片此时即将被替换，只把按钮退回未答。'''
        待=自身.当前审批()
        if 自身.作答.已答 or not 待.可作答:
            return
        自身.作答=自身.作答.已答后()
        自身.刷新()
        try:
            待.作答(结果)
        except 审批错误:
            if not 自身.活跃:
                return#卸下后不再写页面
            自身.作答=自身.作答.退回未答()
            自身.刷新()

    def 点击_拒绝按钮(自身):
        '拒绝'
        自身.提交(拒绝词)

    def 点击_允许按钮(自身):
        '允许一次'
        自身.提交(放行词)

    def 按下键(自身,事件:object):
        'Enter 允许一次，Escape 拒绝。输入框、按钮和输入法组合不接管'
        目标=事件.target
        焦点=自身.属性['页面能力'].页面焦点元素()
        if 焦点 == None or 事件.defaultPrevented or 自身.根.contains(焦点) is not True:
            return#焦点不在卡片里，这个键归别处
        if 目标.closest(输入框选择器) is not None:
            return#输入框自己要用这个键
        键=事件.key
        if 键!='Enter' and 键!='Escape':
            return
        if 键=='Enter' and 目标.closest(按钮选择器) is not None:
            return#按钮自己响应 Enter
        if 事件.ctrlKey or 事件.metaKey or 事件.altKey or 事件.shiftKey:
            return#带修饰键的组合不接管
        事件.preventDefault()
        事件.stopPropagation()
        if 事件.repeat or 事件.isComposing is True or 事件.keyCode==229:
            return#229 是输入法候选
        if 键=='Enter':
            自身.点击_允许按钮()
            return
        自身.点击_拒绝按钮()

    def 拆除(自身):
        '卸下后不再写页面'
        自身.活跃=False
        super().拆除()
