'撰写区里的一次审批：理由、可选详情、拒绝和允许一次'
from pywebbridge.元素 import div,text
from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式#拒绝与允许
from ..ui_基础界面组件 import 状态点标记,状态点所有样式 as 状态点样式#等待或进行中
from ..ui_基础界面组件 import 组件
from .样式_审批面板 import 样式模块,所有样式 as 审批样式

__all__=['审批面板','样式模块','所有样式']

所有样式=(*审批样式,*按钮样式,*状态点样式)

输入框选择器='input, textarea, select, [contenteditable="true"], [contenteditable=""]'#不接管的输入
按钮选择器='button, a[href], [role="button"]'#Enter 留给控件自己


class 审批面板(组件):
    '一条待处理审批。撰写链按登记复用同一实例，换审批只换份额'
    __样式表__=所有样式
    需要页面能力=True#按下键要读页面焦点元素
    必需份额=('matched','renderSlot')

    def __init__(自身,属性):
        '只存作答态与它属于哪一条审批'
        super().__init__(属性)
        自身.键=None#已答态属于哪一条审批
        自身.已答=False#按钮是否禁用
        自身.活跃=True#卸下后不再写页面

    def 待(自身):
        '这一条审批'
        return 自身.属性['matched']

    def 对齐键(自身):
        '换了一条审批就把作答态清掉，上一条的已答不能带过来'
        键=自身.待().key
        if 键==自身.键:
            return
        自身.键=键
        自身.已答=False#新的一条还没答过

    def 标题文(自身):
        '有展示句用展示句。没有就用越权执行这句中文'
        待=自身.待()
        if type(待.展示理由) is str:
            return 待.展示理由#展示文字本身就是中文
        if 待.理由 is not None:
            return 待.理由#请求方或审计理由
        return f'工具 {待.工具名} 请求越权执行'#中文表原文

    def 渲染(自身):
        '等待条、标题、详情与两个动作。根是整张卡片'
        自身.对齐键()
        待=自身.待()
        态='ongoing' if 自身.已答 else 'warning'
        体子=[div({'class':'headline','data-dsh-css':样式模块},text(自身.标题文()))]
        if 待.调用 is not None:
            详情=自身.属性['renderSlot']('conversation.approval.detail',{'callId':待.调用})#详情槽按调用认这一条
            if 详情 is not None:
                体子.append(div({'class':'command','data-dsh-css':样式模块},详情))
        条=div({'class':'strip','data-dsh-css':样式模块},状态点标记(状态=态),'等待审批')
        体=div({
            'class':'body',
            'data-dsh-css':样式模块,
            'data-approval-scroll':'',
            'role':'group',
            'aria-label':'审批详情',
            'tabIndex':0,
        },*体子)
        动作=div({'class':'actionRow','data-dsh-css':样式模块},
            按钮('拒绝',变体='outline',附加类='reject',禁用=自身.已答,按下=自身.点击_拒绝按钮),
            按钮('允许一次',变体='primary',禁用=自身.已答,按下=自身.点击_允许按钮))
        return div({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-approval-key':待.key,
            'aria-busy':'true' if 自身.已答 else 'false',
            '键按下时':自身.按下键,
        },div({'class':'card','data-dsh-css':样式模块},条,体,动作))

    def 提交(自身,结果):
        '同一条只结算一次。作答抛错就把按钮恢复，让人还能再点'
        待=自身.待()
        if 自身.已答 or not 待.可作答:
            return
        自身.已答=True#先禁用，作答抛错再恢复
        自身.刷新()
        try:
            待.作答(结果)
        except Exception:
            if 自身.活跃:
                自身.已答=False
                自身.刷新()

    def 点击_拒绝按钮(自身):
        '拒绝'
        自身.提交('rejected')

    def 点击_允许按钮(自身):
        '允许一次'
        自身.提交('allowed-once')

    def 按下键(自身,事件):
        'Enter 允许一次，Escape 拒绝。输入框、按钮和输入法组合不接管'
        元素=事件.target
        焦点=自身.属性['页面能力'].页面焦点元素()
        if 焦点 == None or 事件.defaultPrevented or 自身.根.contains(焦点) is not True:
            return
        if 元素.closest(输入框选择器) is not None:
            return
        键=事件.key
        if 键!='Enter' and 键!='Escape':
            return
        if 键=='Enter' and 元素.closest(按钮选择器) is not None:
            return
        if 事件.ctrlKey or 事件.metaKey or 事件.altKey or 事件.shiftKey:
            return
        事件.preventDefault()
        事件.stopPropagation()
        if 事件.repeat or 事件.isComposing is True or 事件.keyCode==229:
            return#229 是输入法候选
        if 键=='Enter':
            自身.提交('allowed-once')
            return
        自身.提交('rejected')

    def 拆除(自身):
        '卸下后不再写页面'
        自身.活跃=False
        super().拆除()
