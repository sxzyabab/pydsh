'三列帧：左右两列各自成轨，中列是主面板。底栏、浮层、抽屉遮罩与前导座都挂在这一层'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_通用设置 import 会话列表变了
lazy from ...工具.线程调度 import 线程调度器#列宽过渡的落定计时走进程内定时堆
lazy from .列宽 import 侧栏默认, 窄屏收起, 右栏默认比, 抽屉断点
lazy from .异常 import 布局错误
lazy from .帧部件 import 格子, 抽屉遮罩, 拖柄
lazy from .文档标题 import 文档标题
lazy from .服务 import 布局变了,布局信息
lazy from .样式_应用帧 import 样式模块, 所有样式
lazy from .主题呈现 import 主题呈现器

__all__=['应用帧']

主题变了='theme/change'#主题服务广播

窄屏查询='(max-width:'+str(窄屏收起-1)+'px)'#窄于自动收起断点
抽屉查询='(max-width:'+str(抽屉断点-1)+'px)'#窄于抽屉断点
落定毫秒=600#列宽过渡的最长时长。过渡动画在它之内一定结束


class 应用帧(组件):
    '''三列帧。九个格子、两个拖柄与各槽的盒每轮由 渲染 重新交成一棵。

    格子上的惰性、全局面板与前导座都直接写进描述属性，不再记上一次写过的布尔。
    列宽不在这里算：两个偏好变量写在根的内联样式上，
    夹紧、断点与抽屉宽度都由样式表按变量推。
    槽位盒由 renderSlot 交回，同一槽同一主人永远是同一个节点，每轮重新取是安全的。'''
    __样式表__=所有样式
    必需份额=('renderSlot','布局','会话面','主题')
    需要页面能力=True#断点查询与槽盒都要这一页
    __监听事件__=(布局变了,主题变了,会话列表变了)#主面板、主题与会话列表都可能换这一帧

    def __init__(自身,属性:dict):
        '只记状态与份额，节点每轮由 渲染 重新交'
        super().__init__(属性)
        自身.布局信息=布局信息()#首轮 渲染 先算档位再读它
        自身.活动面板标识=None
        自身.窄屏=False#视口窄于自动收起断点
        自身.窄到抽屉=False#视口窄于抽屉断点
        自身.侧栏收起=False
        自身.抽屉=False#抽屉模式：窄到抽屉断点，且没有原生标题栏
        自身.抽屉开着=False
        自身.显示右栏=False
        自身.拖着=False
        自身.动画中=False
        自身.过渡即时=False
        自身.侧栏份额宽=0
        自身.上轮轨道=None#上一轮的 (收起, 显示右栏)
        自身.上轮档位=None#上一轮的 (抽屉, 收起)
        自身.宿主窗标题栏=False
        自身.宿主达尔文=False
        自身.已搭骨架=False
        自身.帧样式=''
        自身.拖动=None#一次拖拽的现场：边、起点、基线、指针号、摘监听
        自身.落定计时=None
        自身.上次主题=object()
        自身.呈现=None
        自身.标题=None
        自身.退订断点=[]

    ################################ 描述 ################################

    def 渲染(自身)->object:
        '读一遍布局与档位，再把九个格子和各槽的盒交成一棵'
        if not 自身.已搭骨架:
            自身.备好现场()
        自身.读布局与算档位()
        自身.推进动画()
        自身.推动主题与标题()
        #侧栏、主列、右栏和底行先问槽，前导只在侧栏完全藏起时要
        槽=自身.属性['renderSlot']
        侧栏盒=槽('sidebar',{
            'collapsed':自身.侧栏收起,
            'width':自身.侧栏份额宽,
        })
        主盒=槽('main',{},{'entryKey':自身.主面板键()})
        右栏盒=槽('rightbar',{
            'width':'100%',#列宽由样式给，面板铺满这一列
            'autoFullscreen':自身.抽屉,#窄于抽屉断点时面板自动全屏
        })
        底行盒=槽('shell.bottom',{})
        罩层盒=槽('shell.overlay',{})
        前导盒=None
        if 自身.需要前导():
            前导盒=槽('shell.leading',{})
        抽屉开着='' if 自身.抽屉开着 else None#惰性是纯布尔标记，没有值
        信息=自身.布局信息
        return div({
            'class':'frame',
            'data-dsh-css':样式模块,
            'data-sidebar-collapsed':'true' if 自身.侧栏收起 else None,
            'data-sidebar-drawer':'true' if 自身.抽屉 else None,
            'data-sidebar-instant':'true' if 自身.过渡即时 else None,
            'data-rightbar-collapsed':'true' if not 自身.显示右栏 else None,
            'data-rightbar-fullscreen':'true' if 信息.右栏全屏 else None,
            'data-rightbar-instant':'true' if 信息.右栏瞬切 else None,
            'data-dragging':'true' if 自身.拖着 else None,
            'data-animating':'true' if 自身.动画中 else None,
            'style':自身.帧样式,
        },
            格子('sidebarCol',{
                'data-dsh-css':样式模块,'inert':抽屉开着,
            },侧栏盒),
            格子('centerCol',{
                'data-dsh-css':样式模块,'inert':抽屉开着,
                'data-global-panel':'' if 自身.活动面板标识 is not None else None,
            },主盒),
            格子('rightbarCol',{
                'data-dsh-css':样式模块,'data-rightbar-col':'','inert':抽屉开着,
            },右栏盒),
            格子('bottomRow',{
                'data-dsh-css':样式模块,'data-shell-bottom':'','inert':抽屉开着,
            },底行盒),
            格子('overlayLayer',{
                'data-dsh-css':样式模块,'data-shell-overlay':'',
            },罩层盒),
            抽屉遮罩(自身.点击遮罩),
            格子('leadingSeat',{
                'data-dsh-css':样式模块,'data-shell-leading':'','inert':抽屉开着,
            },前导盒),
            拖柄('sidebar',自身.计算按下回调('sidebar')),
            拖柄('rightbar',自身.计算按下回调('rightbar')),
        )

    ################################ 现场 ################################

    def 备好现场(自身):
        '读一次宿主姿态，订阅两个断点，建出标题与主题两个落地件'
        能力=自身.属性['页面能力']
        根元素=能力.页面根节点()
        自身.宿主窗标题栏=根元素.hasAttribute('data-windows-titlebar') is True
        自身.宿主达尔文=根元素.getAttribute('data-platform')=='darwin'
        自身.退订断点.append(能力.订阅媒体查询(窄屏查询,自身.窄屏变了))
        自身.退订断点.append(能力.订阅媒体查询(抽屉查询,自身.抽屉变了))
        自身.窄屏=能力.媒体查询命中(窄屏查询) is True
        自身.窄到抽屉=能力.媒体查询命中(抽屉查询) is True
        自身.标题=文档标题(能力,自身.属性['会话面'])
        自身.呈现=主题呈现器(能力.会话)
        自身.已搭骨架=True

    def 读布局与算档位(自身):
        '读一遍布局服务，算出侧栏、右栏与两个偏好变量'
        布局=自身.属性['布局']
        信息=布局.读列宽偏好()
        自身.布局信息=信息
        自身.活动面板标识=布局.读活动面板标识()
        抽屉=自身.窄到抽屉 and not 自身.宿主窗标题栏
        收起=(not 信息.窄展开) if 自身.窄屏 else (信息.侧栏宽==0)
        自身.抽屉=抽屉
        自身.侧栏收起=收起
        自身.抽屉开着=抽屉 and not 收起
        自身.显示右栏=信息.右栏显示 and 信息.右栏轨道
        if 收起:
            侧栏偏好=0
        elif 信息.侧栏宽==0:
            侧栏偏好=侧栏默认
        else:
            侧栏偏好=信息.侧栏宽
        if 信息.右栏宽 is None:
            右栏偏好=str(round(右栏默认比*100))+'%'
        else:
            右栏偏好=str(信息.右栏宽)+'px'
        列右=右栏偏好 if 自身.显示右栏 else '0px'
        自身.帧样式=('--dsh-frame-sidebar-pref:'+str(侧栏偏好)+'px;'
            +'--dsh-frame-rightbar-pref:'+列右)
        #抽屉里的侧栏按视口夹紧，其余场合就是一个像素偏好
        自身.侧栏份额宽=('min('+str(侧栏偏好)+'px, calc(100vw - 48px))'
            if 抽屉 else 侧栏偏好)

    def 推进动画(自身):
        '轨道一开一合才缓动。过渡结束或到了落定时刻就撤掉动画标记'
        轨道=(自身.侧栏收起,自身.显示右栏)
        if 自身.上轮轨道 is None:
            自身.上轮轨道=轨道
        elif 轨道!=自身.上轮轨道:
            自身.上轮轨道=轨道
            自身.动画中=True
            自身.等落定()
        档位=(自身.抽屉,自身.侧栏收起)
        if 自身.上轮档位 is None:
            自身.过渡即时=True
            自身.上轮档位=档位
        elif 档位!=自身.上轮档位:
            自身.过渡即时=自身.抽屉 and 自身.侧栏收起 and 自身.上轮档位[1]
            自身.上轮档位=档位

    def 等落定(自身):
        '重排一次落定计时。上一笔还没到就取消它'
        自身.取消落定()
        自身.落定计时=线程调度器.排期(落定毫秒,自身.落定)

    def 取消落定(自身):
        '撤掉还没到的落定计时'
        if 自身.落定计时 is not None:
            自身.落定计时()
            自身.落定计时=None

    def 落定(自身):
        '过渡已经走完，之后视口变化不再缓动'
        自身.落定计时=None
        if 自身.动画中 is not True:
            return
        自身.动画中=False
        自身.刷新()

    ################################ 槽位 ################################

    def 需要前导(自身)->bool:
        '抽屉模式，或达尔文上侧栏完全藏起。两者的控件都在框的左上'
        return 自身.抽屉 or (自身.宿主达尔文 and 自身.侧栏收起)

    def 主面板键(自身)->object:
        '主槽里要画哪一格。空选择时是对话'
        if 自身.活动面板标识 is None:
            return 'conversation'
        return 自身.活动面板标识

    ################################ 主题与标题 ################################

    def 推动主题与标题(自身):
        '主题快照变了才写文档，标题每次都算但只在变了才写'
        快照=自身.属性['主题'].取主题()
        if 快照 is not 自身.上次主题:
            自身.上次主题=快照
            自身.呈现.施加(快照)
        自身.标题.写入(自身.活动面板标识 is None)

    ################################ 断点 ################################

    def 窄屏变了(自身,命中:bool):
        '跨过自动收起断点才重算'
        自身.窄屏=命中 is True
        自身.属性['布局'].报告视口档位(自身.窄屏,自身.窄到抽屉)
        自身.刷新()

    def 抽屉变了(自身,命中:bool):
        '跨过抽屉断点才重算'
        自身.窄到抽屉=命中 is True
        自身.属性['布局'].报告视口档位(自身.窄屏,自身.窄到抽屉)
        自身.刷新()

    def 点击遮罩(自身,*位置参数:object):
        '抽屉开着时点遮罩收起'
        if 自身.抽屉开着:
            自身.属性['布局'].切换侧栏()

    ################################ 拖拽 ################################
    #拖柄与格子每轮都是新节点，指针的移动与松开只能挂在文档上，
    #否则刷新一次就丢监听。基线在按下那一刻向页面量一次，之后整段位移都从这里算。

    def 计算按下回调(自身,边:str)->可调用:
        '给一条拖柄算下按回调'
        def 按下(事件:object):
            '主键按下才开始拖'
            if 事件.button!=0 or 自身.拖动 is not None:
                return
            事件.preventDefault()
            现场={
                '边':边,
                '起点':事件.clientX,
                '基线':自身.列宽基线(边),
                '指针':事件.pointerId,
                '摘':None,
            }
            自身.拖动=现场
            现场['摘']=自身.听拖动(边,事件.pointerId)
            自身.拖着=True
            自身.刷新()
        return 按下

    def 列宽基线(自身,边:str)->int|float:
        '这一列此刻画出来的宽度。夹紧与收起都由样式算，只在这里向页面量一次'
        列=None
        if 自身.根 != None:
            列=自身.根.查询元素('.sidebarCol' if 边=='sidebar' else '.rightbarCol')
        if 列 == None:
            raise 布局错误('拖柄按下时这一列还没有节点')
        return 列.getBoundingClientRect().width

    def 听拖动(自身,边:str,指针:object)->可调用:
        '文档上的移动、松开与取消。返回一次性摘除器'
        能力=自身.属性['页面能力']

        def 移动(事件:object):
            '这一根指针在移动时就把位移交给布局'
            if 事件.pointerId!=指针:
                return
            自身.提交位移(边,事件.clientX)

        def 松开(事件:object):
            '抬起时把最后一点位移交出去，再收尾'
            if 事件.pointerId!=指针:
                return
            自身.提交位移(边,事件.clientX)
            自身.收拖动()

        def 取消(事件:object):
            '指针被取消也算这一笔结束，不再写宽'
            if 事件.pointerId!=指针:
                return
            自身.收拖动()

        能力.监听页面事件('pointermove',移动)
        能力.监听页面事件('pointerup',松开)
        能力.监听页面事件('pointercancel',取消)
        已摘=[False]

        def 摘():
            '摘下三个页面监听。重复调用是空操作'
            if 已摘[0]:
                return
            已摘[0]=True
            能力.摘页面事件('pointermove',移动)
            能力.摘页面事件('pointerup',松开)
            能力.摘页面事件('pointercancel',取消)

        return 摘

    def 提交位移(自身,边:str,横坐标:object):
        '基线加上指针位移。右栏贴右缘，方向相反'
        if 自身.拖动 is None:
            return
        位移=横坐标-自身.拖动['起点']
        布局=自身.属性['布局']
        if 边=='sidebar':
            布局.写入侧栏宽(自身.拖动['基线']+位移)
        else:
            布局.写入右栏宽(自身.拖动['基线']-位移)

    def 收拖动(自身):
        '这一笔拖完，摘掉页面监听并让列宽过渡恢复'
        现场=自身.拖动
        自身.拖动=None
        if 现场 is not None and callable(现场['摘']):
            现场['摘']()
        自身.拖着=False
        自身.刷新()

    ################################ 拆除 ################################

    def 拆除(自身):
        '撤计时、摘拖动、退断点订阅、拆标题与主题'
        自身.取消落定()
        现场=自身.拖动
        自身.拖动=None
        if 现场 is not None and callable(现场['摘']):
            现场['摘']()
        for 退 in 自身.退订断点:
            if callable(退):
                退()
        自身.退订断点=[]
        if 自身.呈现 is not None:
            自身.呈现.拆除()
            自身.呈现=None
        if 自身.标题 is not None:
            自身.标题.拆除()
            自身.标题=None
        super().拆除()
