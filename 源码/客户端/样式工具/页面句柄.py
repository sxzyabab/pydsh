'''一页的窗口、文档与样式册，以及交给组件的窄门面。

页面能力只放组件真正需要的那几项。建树、挂样式、页面会话本身都不在门面里：
组件拿不到文档与窗口，也就没有第二条建树或改样式的路。

两处例外直接持有裸 document，不走页面会话.创建元素：
远程连接/服务端/登录页.py 与 脚本域_iframe/iframe.py。前者是认证之前的一次性页面，
后者是脚本域的 iframe 工厂，都不在渲染树内，手上只有 document 没有页面会话。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..ui_入口 import 发起页#剪贴板属于发起的页
lazy from .页面样式 import 页面样式工具,样式册
lazy from .样式编译 import 样式声明,样式编译工具

__all__=['剪贴板工具','页面会话','页面能力']


class 剪贴板工具:
    '发起页的剪贴板写入'

    @staticmethod
    def 写剪贴板(文本:str)->bool:
        '写进发起这条调用的页的剪贴板。没有发起的页或宿主拒收时返回 False'
        页=发起页()
        if 页 is None:
            return False
        窗口=页.窗口
        剪贴板=窗口.navigator.clipboard#宿主剪贴板
        if 剪贴板 == None:
            return False
        try:
            剪贴板.writeText(文本)
        except Exception:
            #宿主拒收，例如没有用户手势或权限被拒
            return False
        return True



class 页面能力:
    '一页上组件能碰的桥能力。门面只放子组件必须的，其余一律不给'
    def __init__(自身,会话:页面会话):
        自身.会话=会话

    def 视口尺寸(自身)->dict:
        '这一页的视口宽高。浮层夹进视口的唯一来源'
        窗口=自身.会话._窗口
        return {'宽':窗口.innerWidth,'高':窗口.innerHeight}

    def 媒体查询命中(自身,条件:str)->bool:
        '这一条媒体查询当前是否命中。断点判断只走这一处'
        return 自身.会话._窗口.matchMedia(条件).matches is True

    def 订阅媒体查询(自身,条件:str,变了:可调用)->可调用:
        '跨越这条媒体查询时回调。返回退订器。变了收一个布尔'
        查询=自身.会话._窗口.matchMedia(条件)
        def 跨越(事件:object):
            '命中状态变了'
            变了(事件.matches==True)
        查询.addEventListener('change',跨越)
        def 退订():
            '摘掉这条监听'
            查询.removeEventListener('change',跨越)
        return 退订

    def 页面标题(自身,文本:str|None=None)->str|None:
        '读或写这一页的标题。文本为 None 时只读'
        文档=自身.会话._窗口.document
        if 文本 is None:
            return 文档.title
        文档.title=文本

    def 顶部净空(自身,最小:int|float)->int|float:
        '浮层距视口顶至少要留多少。与视口尺寸同属定位'
        return 页面样式工具.覆盖层顶边距(自身.会话._窗口,最小)

    def 页面根节点(自身)->object:
        '这一页的 documentElement。宿主属性写在它上面'
        return 自身.会话.页面根节点()

    def 页面焦点元素(自身)->object:
        '当前获得焦点的页面元素。点外判断与焦点归还'
        return 自身.会话.页面焦点元素()

    def 基地址(自身)->str:
        '这一页的基地址。资源相对路径解析'
        return 自身.会话.基地址()

    def 页面可见性(自身)->str:
        '只许用来暂停轮询与关提示，不许用来改渲染'
        return 自身.会话.页面可见性()

    def 写剪贴板(自身,文本:str)->bool:
        '写进这一页的剪贴板。宿主拒收时返回 False'
        return 剪贴板工具.写剪贴板(文本)

    def 剪贴板可用(自身)->bool:
        '宿主有没有剪贴板接口。要按它决定画不画复制按钮，就别自己去摸窗口'
        窗口=自身.会话._窗口
        return getattr(getattr(窗口,'navigator',None),'clipboard',None) != None

    ################################ 页面访问 ################################

    def 按ID查询元素(自身,标识:str)->object:
        '按标识找页面元素。文档级查询，收窄到五项之前没有替代路径'
        return 自身.会话.按ID查询元素(标识)

    def 监听页面事件(自身,事件名:str,回调:可调用,选项:object=None):
        '在 document 上挂监听。拖动手势要用它，替代路径还没有'
        自身.会话.监听页面事件(事件名,回调,选项)

    def 摘页面事件(自身,事件名:str,回调:可调用,选项:object=None):
        '摘掉 document 上的监听'
        自身.会话.摘页面事件(事件名,回调,选项)

    def 读存储(自身,键名:str)->object:
        '读一份页面级偏好。进程内一份，不碰浏览器存储'
        return 自身.会话.偏好.get(键名)

    def 写存储(自身,键名:str,取值:object)->bool:
        '写一份页面级偏好'
        自身.会话.偏好[键名]=取值
        return True

    def 取页状态(自身,键名:str,新建:可调用|None=None)->object:
        '这一页这个键的组件状态。同一页同一键始终是同一份'
        return 自身.会话.取页状态(键名,新建)


class 页面会话:
    '一页的窗口、文档与样式册。一页一份，随这一页的渲染会话释放。页面能力在构造时建好'
    def __init__(自身,窗口:object):
        自身.窗口=窗口#这一页的 JS 窗口。页级对象只在这里留引用
        自身._窗口=窗口
        自身._文档=窗口.document
        自身.样式=样式册(自身._文档)
        自身.页状态={}#组件按名字取的页级状态，同一页共享
        自身.偏好={}#页面级持久偏好。进程内字典，不借浏览器存储
        自身.能力=页面能力(自身)#交给组件的窄门面，一页一份
        自身.上下文=None#装配时填。组件的事实订阅经这里落到这棵树的监听见上
        自身.事实监听={}#事实名到 [(回调, 退订)]，拆除时整表退

    def 监听事实(自身,事实名:str,回调:可调用)->可调用:
        '''订一条事实，交回退订。事实名是服务模块导出的常量，回调无参：
        广播带的载荷一律丢掉，订阅方醒来自己读，与 TS 服务端的 ctx.on 同形。'''
        if 自身.上下文 is None:
            raise RuntimeError('这一页还没有装配上下文，事实订阅无处落')
        记=自身.事实监听.setdefault(事实名,[])

        def 变化(*_忽略:object):
            '广播可能带载荷，订阅方只关心"变了"'
            回调()

        退=自身.上下文.监听(事实名,变化)
        项=[回调,退]
        记.append(项)

        def 退订():
            '重复退订是空操作'
            if 项 in 记:
                记.remove(项)
            退()
        return 退订

    def 退全部事实(自身):
        '整页作废时一次退完，单条失败不挡其余'
        表=自身.事实监听
        自身.事实监听={}
        for 记 in 表.values():
            for 项 in 记:
                try:
                    项[1]()
                except Exception:
                    pass

    def 取页状态(自身,键名:str,新建:可调用|None=None)->object:
        '这一页这个键的组件状态。没有就按 新建 造一份，之后同一键都返回它'
        已有=自身.页状态.get(键名)
        if 已有 is not None:
            return 已有
        取值=新建() if 新建 is not None else {}
        自身.页状态[键名]=取值
        return 取值

    def 创建元素(自身,说明:object)->object:
        '在这一页建出这棵描述。整棵描述一次编码送过去，往返次数与树深度无关'
        return 自身._文档.创建元素(说明)

    def 查询元素(自身,选择器:str)->object:
        '按选择器找页面元素。调用方拿到节点，不拿文档'
        return 自身._文档.查询元素(选择器)

    def 按ID查询元素(自身,标识:str)->object:
        '按标识找页面元素。调用方拿到节点，不拿文档'
        return 自身._文档.按ID查询元素(标识)

    def 基地址(自身)->str:
        '这一页的基地址。文档引用只在管理器里'
        return 自身._文档.baseURI

    def 页面焦点元素(自身)->object:
        '当前获得焦点的页面元素。文档引用只在管理器里'
        return 自身._文档.activeElement

    def 页面可见性(自身)->str:
        '这一页的可见性状态。文档引用只在管理器里'
        return 自身._文档.visibilityState

    def 页面根节点(自身)->object:
        '这一页的根元素。返回节点，不返回文档'
        return 自身._文档.documentElement

    def 页面主体节点(自身)->object:
        '这一页的 body。返回节点，不返回文档'
        return 自身._文档.body

    def 挂到页面头(自身,节点:object):
        '把节点挂到 head。文档引用只在管理器里'
        自身._文档.head.追加子节点(节点)

    def 监听页面事件(自身,事件名:str,回调:可调用,选项:object=None):
        '在 document 上挂监听。文档引用只在管理器里'
        if 选项 is None:
            自身._文档.addEventListener(事件名,回调)
            return None
        自身._文档.addEventListener(事件名,回调,选项)
        return None

    def 摘页面事件(自身,事件名:str,回调:可调用,选项:object=None):
        '摘掉 document 上的监听。文档引用只在管理器里'
        if 选项 is None:
            自身._文档.removeEventListener(事件名,回调)
            return None
        自身._文档.removeEventListener(事件名,回调,选项)
        return None

    def 读样式值(自身,节点:object,属性名:str)->str:
        '读这个节点上的计算样式值。窗口引用只在管理器里'
        return 自身._窗口.getComputedStyle(节点).getPropertyValue(属性名)

    def 挂载样式(自身,声明:样式声明|dict|list|tuple):
        '声明可以是 样式声明、描述 dict、或它们的序列；描述在这里收成 样式声明。同一标识这一页只插一次'
        if isinstance(声明,dict):
            自身.样式.挂载(样式编译工具.读取样式(声明))
        elif isinstance(声明,样式声明):
            自身.样式.挂载(声明)
        else:
            自身.样式.挂载(样式编译工具.收样式描述表(声明))
