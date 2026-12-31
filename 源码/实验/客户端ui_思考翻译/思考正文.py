'一块展开的思考：译文、原文切换和失败重试'
lazy from pywebbridge.元素 import div,span#元素描述构造器
lazy from ...客户端.ui_基础界面组件 import (
    按钮,
    描边图标集,
    组件,
    组件工具,
)#共享按钮、图标与组件基类
lazy from .偏好 import 翻译偏好#已解析的提供方与目标语言
lazy from .翻译 import 思考翻译,翻译展示状态#翻译控制器与展示快照
lazy from .偏好表单 import 翻译偏好变了#偏好变化事件名
lazy from .样式_思考翻译 import 样式模块,所有样式 as 思考样式#本块样式

__all__=['思考正文']


class 思考正文(组件):
    '渲染译文。失败重试前保留完整原文'
    __样式表__=(*思考样式,)
    必需份额=('翻译偏好','translate','renderFactorySlot')
    __监听事件__=(翻译偏好变了,)

    def __init__(自身,属性):
        '记下译文状态与这一展开区的控制器'
        super().__init__(属性)
        自身.状态=翻译展示状态()
        自身.看原文=False
        自身.控制器=None
        自身.选择键=None

    def 同步翻译(自身):
        '偏好、语言或上限变了就换控制器；原文变了就交给控制器'
        #目标语言为 auto 时改用界面语言
        偏好源=自身.属性['翻译偏好']
        偏好=偏好源.读偏好()
        最大字符=偏好源.读上限()
        目标语言=偏好.实际目标语言('zh')#界面只有中文，auto 就落到中文
        文本=自身.属性['text'] if 'text' in 自身.属性 and 自身.属性['text'] is not None else ''
        进行中='running' in 自身.属性 and 自身.属性['running'] is True
        选择键=(偏好.提供方,目标语言,最大字符,自身.属性['translate'])
        #选择键变化时丢掉旧译文并新建控制器
        if 选择键!=自身.选择键:
            自身.状态=翻译展示状态(文本=文本)
            自身.控制器=思考翻译(翻译偏好(提供方=偏好.提供方,目标语言=目标语言),
                最大字符,自身.属性['translate'],自身.发布)
            自身.选择键=选择键
        #控制器在时把当前原文和进行中交进去
        if 自身.控制器 is not None:
            自身.控制器.更新(文本,进行中)

    def 发布(自身,状态):
        '控制器交出的展示状态。发布发生在 渲染 之内，刷新由 重试 自己补'
        自身.状态=状态

    def 渲染(自身):
        '工具栏和原文或译文'
        #失败或正在看原文时，正文用原文
        自身.同步翻译()
        文本=自身.属性['text'] if 'text' in 自身.属性 and 自身.属性['text'] is not None else ''
        进行中='running' in 自身.属性 and 自身.属性['running'] is True
        显示原文=自身.状态.采用原文(自身.看原文)
        if 显示原文:
            动作文案='查看译文'
            正文=文本
        else:
            动作文案='查看原文'
            正文=自身.状态.文本
        #工具栏放切换；待定出转圈，失败出重试
        工具子=[按钮(子节点=动作文案,尺寸='sm',变体='ghost',禁用=自身.状态.失败,
            附加类='viewToggle',额外属性={'data-dsh-css':样式模块},按下=自身.切换)]
        if 自身.状态.待定:
            工具子.append(span({'role':'status','aria-label':'正在翻译思考内容'},
                描边图标集.加载描边({'size':14,'class':'spinner','data-dsh-css':样式模块})))
        if 自身.状态.失败:
            工具子.append(span({'class':'failure','data-dsh-css':样式模块,'role':'status'},
                '翻译暂不可用，已显示原文'))
            工具子.append(按钮(子节点='重试',尺寸='sm',变体='ghost',
                额外属性={'data-dsh-css':样式模块},按下=自身.重试))
        #正文交给 reasoning.content，标签用中文
        标签={'code':{'copyLabel':'复制','copiedLabel':'已复制',
            'toolbarLabels':{'codeLabel':'代码块','wrapLabel':'自动换行','unwrapLabel':'不换行'}},
            'footnotes':'脚注'}
        内容=自身.属性['renderFactorySlot']('conversation.chat.reasoning.content',
            {'text':正文,'running':进行中,'labels':标签})
        根子=[div({'class':'toolbar','data-dsh-css':样式模块},*工具子)]
        if type(内容) in (list,tuple):
            根子.extend(内容)
        elif 组件工具.是页面节点(内容):
            根子.append(内容)
        #根上标出阶段，以及正在看原文还是译文
        return div({'data-cot-translation':'true',
            'data-translation-state':自身.状态.阶段(),
            'data-translation-view':自身.状态.视图(自身.看原文)},*根子)

    def 切换(自身):
        '在原文和译文之间切换'
        自身.看原文=自身.状态.切换后看原文(自身.看原文)
        自身.刷新()

    def 重试(自身):
        '重试尚未翻译的片段'
        if 自身.控制器 is None:
            return
        自身.控制器.重试()
        自身.刷新()

    def 拆除(自身):
        '控制器随这一块结束'
        自身.控制器=None
        super().拆除()
