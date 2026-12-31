'只读的 Cordis 定义卡：展开后有宿主和客户端源码'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,pre,section,span
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...客户端.ui_基础界面组件 import 代码块规格
lazy from ...客户端.ui_基础界面组件 import 代码块样式
lazy from .卡片模型 import 定义卡,卡片工具
lazy from .状态 import 状态工具,清单变了
lazy from .ui_准备行 import 准备卡
lazy from .ui_构件 import 代码图标,检视图标,上箭头图标,分隔点,行图标座
lazy from .样式_定义行 import 样式模块,所有样式
lazy from ...客户端.ui_基础界面组件 import 文字闪烁所有样式

__all__=['定义行']

读数文=frozendict({
    'idle':'待激活',
    'client-pending':'Client 待激活',
    'running':'运行中',
    'removed':'已移除',
})

序号=0


class 定义行(组件):
    '只读的定义卡。展开后有宿主和客户端源码'
    __样式表__=(*所有样式,*代码块样式,*文字闪烁所有样式)
    必需份额=('block','callId','清单','已加载')
    __监听事件__=(清单变了,)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记展开态与选中的源码页，其余每轮从份额算'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.已展开=False
        自身.选中源='host'
        自身.已初选=False
        global 序号
        序号=序号+1
        自身.标识='cordis-src-'+str(序号)

    def 渲染(自身)->object:
        '先按这一轮份额算读数、名字、源码页与可展状态，再交卡片与展开体'
        属性=自身.属性
        if 属性.get('phase')=='preparing':
            return 准备卡(属性.get('toolName'),'注册 Cordis 插件',样式模块)
        调用块=属性['block']
        已落定='kind' in 调用块
        原文=卡片工具.参数原文(调用块,已落定)
        参数=卡片工具.解析参数(原文)
        代码=None
        if 参数 is not None:
            代码值=参数.get('code')
            if isinstance(代码值,dict):
                代码=代码值
        状态=卡片工具.调用状态(调用块)
        输出=卡片工具.结果文本(调用块) if 已落定 else None
        元=卡片工具.元对象(调用块)
        #还没有 name 时用参数首行
        原始名=None if 原文=='' else 卡片工具.首行(原文)
        if 参数 is None:
            名称=原始名
        else:
            读名=卡片工具.串字段(参数,'name')
            名称=原始名 if 读名 is None else 读名
        卡片=定义卡(
            None if 元 is None else 卡片工具.串字段(元,'pluginId'),
            None if 元 is None else 卡片工具.串字段(元,'packageId'),
            名称,
            None if 参数 is None else 卡片工具.串字段(参数,'purpose'),
            None if 代码 is None else 卡片工具.串字段(代码,'host'),
            None if 代码 is None else 卡片工具.串字段(代码,'client'),
            输出,
            卡片工具.首行(输出) if 状态=='error' and 输出 is not None else None,
            状态,
        )
        清单快照=属性['清单'].读快照()
        已加载=属性['已加载'].读快照()
        #第一次渲染才选定源码页，之后沿用用户点过的
        if 自身.已初选 is not True:
            自身.选中源='client' if 卡片.客户端代码 is not None else 'host'
            自身.已初选=True
        #已移除优先；否则按可见状态，没有行就是 idle
        行数据=自身.查行(清单快照,卡片.插件标识)
        已移除=卡片.插件标识 is not None and 卡片.插件标识 in 清单快照.已移除
        if 已移除:
            读数='removed'
        elif 行数据 is not None and 卡片.包标识 is not None:
            读数=状态工具.可见状态(行数据,卡片.包标识,已加载)
        else:
            读数='idle'
        名称=卡片.名称 if 卡片.名称 is not None else 属性['callId']
        有源=卡片.客户端代码 is not None or 卡片.宿主代码 is not None
        自身.卡片=卡片
        自身.读数=读数
        自身.名称=名称
        自身.有源=有源
        自身.当前源=自身.定源(卡片)
        自身.当前代码=卡片.客户端代码 if 自身.当前源=='client' else 卡片.宿主代码
        自身.可展=有源 or 卡片.输出 is not None
        自身.打开=自身.已展开 is True and 自身.可展 is True
        自身.有错=卡片.错误摘要 is not None
        自身.有插件=卡片.插件标识 is not None
        自身.有检视=属性.get('inspect') is not None
        卡属性={
            'data-dsh-css':样式模块,
            'class':'card',
            'data-tool':'cordis_define',
            'data-state':卡片.状态,
            'data-cordis-status':读数,
        }
        if 读数=='removed':
            卡属性['data-terminal']='true'
        if 卡片.插件标识 is not None:
            卡属性['data-cordis-plugin-id']=str(卡片.插件标识)
        if 卡片.包标识 is not None:
            卡属性['data-cordis-package-id']=str(卡片.包标识)
        子节点=[]
        无障碍=自身.算无障碍(卡片)
        if 无障碍 is not None:
            子节点.append(span({'data-dsh-css':样式模块,'class':'visuallyHidden'},无障碍))
        子节点.append(自身.造行())
        if 自身.打开:
            子节点.append(自身.造体())
        return div(卡属性,*子节点)

    def 算无障碍(自身,卡片:object)->str|None:
        '进行中、失败和中断各有一句读屏文案'
        if 卡片.状态=='running':
            return '正在定义插件'
        if 卡片.状态=='error':
            return '定义失败'
        if 卡片.状态=='stopped':
            return '定义已中断'
        return None

    def 定源(自身,卡片:object)->str:
        '选中的源码页还在就用它，否则按有客户端优先'
        if 自身.选中源=='client' and 卡片.客户端代码 is not None:
            return 'client'
        if 自身.选中源=='host' and 卡片.宿主代码 is not None:
            return 'host'
        if 卡片.客户端代码 is not None:
            return 'client'
        return 'host'

    def 查行(自身,清单快照:object,插件标识:object)->object:
        '在清单里找这个插件的行'
        if 插件标识 is None:
            return None
        for 候选 in 清单快照.行列表:
            if 候选.插件标识==插件标识:
                return 候选
        return None

    def 造行(自身)->object:
        '披露行的横排：前导、标题、分隔点、名字和读数'
        行属性={'data-dsh-css':样式模块,'class':'row'}
        行样式=None
        if 自身.可展:
            行属性['data-expandable']='true'
            行属性['role']='button'
            行属性['tabindex']='0'
            行属性['aria-expanded']='true' if 自身.打开 else 'false'
            行样式={'cursor':'pointer','display':'flex','align-items':'center',
                'min-width':'0','overflow':'hidden','height':'24px'}
            行属性['被点击时']=自身.切换
            行属性['键按下时']=自身.按键
        else:
            行样式={'display':'flex','align-items':'center','min-width':'0',
                'overflow':'hidden','height':'24px'}
        图标=上箭头图标 if 自身.打开 else 代码图标
        名文=str(自身.卡片.错误摘要 if 自身.有错 else 自身.名称)
        子节点=[
            行图标座(图标),
            span({'data-dsh-css':样式模块,'class':'title'},'注册 Cordis 插件'),
            分隔点(样式模块),
            span({
                'data-dsh-css':样式模块,
                'class':'errorSummary' if 自身.有错 else 'name',
            },名文),
        ]
        if 自身.有错 is not True:
            用途=自身.卡片.用途 if 自身.卡片.用途 is not None else '(未填写用途)'
            子节点.append(span({'data-dsh-css':样式模块,'class':'purpose'},用途))
        if 自身.有插件:
            子节点.append(span({'data-dsh-css':样式模块,'class':'readout'},
                span({'data-dsh-css':样式模块,'class':'statusLabel'},读数文[自身.读数])))
        return div(行属性,*子节点,样式=行样式)

    def 造体(自身)->object:
        '正文：源码页、结果、面板提示和检查按钮'
        卡片=自身.卡片
        子节点=[]
        if 自身.有源 and 自身.当前代码 is not None:
            子节点.append(自身.造源区())
        if 卡片.输出 is not None:
            预属性={'data-dsh-css':样式模块,'class':'output'}
            if 卡片.状态=='error':
                预属性['data-error']='true'
            子节点.append(section({'data-dsh-css':样式模块,'class':'codeSection'},
                div({'data-dsh-css':样式模块,'class':'sectionLabel'},'结果'),
                pre(预属性,卡片.输出),
            ))
        if 卡片.插件标识 is not None:
            子节点.append(div({'data-dsh-css':样式模块,'class':'panelHint'},
                '运行控制在左下角设置上方的 Cordis 面板'))
        if 自身.有检视:
            子节点.append(button({
                'data-dsh-css':样式模块,
                'class':'inspectButton',
                'type':'button',
                '被点击时':自身.点击_查看按钮,
            },检视图标,'查看'))
        return div({'data-dsh-css':样式模块,'class':'bodyWrap'},*子节点)

    def 造源区(自身)->object:
        '页签条和当前页的代码块'
        钮列=[]
        for 源 in ('client','host'):
            可用=自身.卡片.客户端代码 is not None if 源=='client' else 自身.卡片.宿主代码 is not None
            钮属性={
                'data-dsh-css':样式模块,
                'class':'sourceTab sourceTabActive' if 自身.当前源==源 else 'sourceTab',
                'type':'button',
                'id':自身.标识+'-'+源,
                'role':'tab',
                'aria-controls':自身.标识,
                'aria-selected':'true' if 自身.当前源==源 else 'false',
            }
            if 可用 is not True:
                钮属性['disabled']=True
            钮属性['被点击时']=自身.点击_源码页(源)
            钮列.append(button(钮属性,'Client' if 源=='client' else 'Host'))
        页签=div({
            'data-dsh-css':样式模块,
            'class':'sourceTabs',
            'role':'tablist',
            'aria-label':'插件代码',
        },*钮列)
        #代码块没有状态也没有事件，整段内容都由这一轮份额决定，所以按纯描述函数造，不交给渲染器安放
        块=代码块规格.描述({
            'code':自身.当前代码,
            'lang':'javascript',
            'copyLabel':'复制',
            'class':'sourceCode',
        })
        面板=div({
            'data-dsh-css':样式模块,
            'class':'sourcePanel',
            'id':自身.标识,
            'role':'tabpanel',
            'aria-labelledby':自身.标识+'-'+自身.当前源,
        },块)
        return section({'data-dsh-css':样式模块,'class':'sourceCard'},页签,面板)

    def 切换(自身,事件:object=None):
        '展开或收起'
        自身.已展开=not 自身.已展开
        自身.刷新()

    def 按键(自身,事件:object):
        '回车和空格也切换'
        if 事件.key!='Enter' and 事件.key!=' ':
            return
        事件.preventDefault()
        自身.切换()

    def 点击_源码页(自身,源:str)->可调用:
        '切换源码页的点击回调'
        def 点击_源码页(事件:object=None):
            自身.选中源=源
            自身.刷新()
        return 点击_源码页

    def 点击_查看按钮(自身,事件:object=None):
        '打开这一次调用的检查'
        回调=自身.属性.get('inspect')
        if 回调 is not None:
            回调()
