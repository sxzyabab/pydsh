'''一页一份的渲染现场：页面、坑、包裹、事件登记。

事件登记是这一页唯一的刷新入口。组件在类上声明 `__监听事件__`，
渲染器在它首轮安放时登记，事件到达时只刷新声明过它的实例。
不向下级联，不做任何比对：谁声明了，谁醒一次，换掉自己那棵。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from contextlib import contextmanager
lazy from inspect import Parameter as 参数, signature as 读签名
lazy from pywebbridge.元素 import div,span#故障面锚点与坑
lazy from pywebbridge.异常 import 桥接服务异常#页面没了整页作废
lazy from ..ui_基础界面组件 import 组件工具#节点判定
lazy from .异常 import 槽组装错误#没有页面时装配失败
lazy from .页面节点 import 故障面,页面节点工具
lazy from .组件呈现 import 组件呈现工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_基础界面组件 import 组件
    from .出口 import 槽位包裹
    from .子槽 import 子槽包裹
    from .登记表 import 槽位只读面

__all__=['渲染会话']


class 按身份查表:
    '按对象身份查表。id 做索引、is 复核，避免对象释放后 id 被复用错认'
    def __init__(自身):
        '空表'
        自身._项表={}#id(键) 到 (键, 值)

    def 读(自身,键:object)->object|None:
        '取键对应的值。不是同一个对象就当没有'
        已存=自身._项表.get(id(键))
        if 已存 is None or 已存[0] is not 键:
            return None
        return 已存[1]

    def 写(自身,键:object,值:object):
        '记下这一对。同一个对象重复写就换掉值'
        自身._项表[id(键)]=(键,值)

    def 忘(自身,键:object):
        '摘掉这一项。没有这一项是空操作'
        已存=自身._项表.get(id(键))
        if 已存 is not None and 已存[0] is 键:
            自身._项表.pop(id(键),None)

    def 清空(自身):
        '整表放掉'
        自身._项表.clear()


class 子槽索引:
    '''同一主人下的子槽包裹索引。

    键是主人身份加槽键：主人是登记条目或工厂定义，都是 dict，不能当 dict 键，
    所以用 id(主人) 索引；主人对象本身由包裹存住，id 不会被回收后复用。'''
    def __init__(自身):
        '空索引'
        自身._项表={}#(id(主人), 槽键) 到 包裹

    def 读(自身,主人身份:int,槽键:str)->子槽包裹|None:
        '取这一格的包裹。已拆的不再复用'
        包裹=自身._项表.get((主人身份,槽键))
        if 包裹 is None or 包裹.已拆:
            return None
        return 包裹

    def 记(自身,主人身份:int,槽键:str,包裹:子槽包裹):
        '记下这一格的包裹'
        自身._项表[(主人身份,槽键)]=包裹

    def 忘(自身,主人身份:int,槽键:str):
        '摘掉这一格。没有这一格是空操作'
        自身._项表.pop((主人身份,槽键),None)

    def 清空(自身):
        '整表放掉'
        自身._项表.clear()


class 工厂记录:
    '一次工厂出现的事实。撤下与复用都读它'
    __slots__=('定义','实例')

    def __init__(自身,定义:object,实例:object):
        '照抄这一份出现的事实'
        自身.定义=定义
        自身.实例=实例


class 渲染会话:
    '一页一份的渲染现场。页面没了之后一切渲染直接返回，不再碰桥'
    def __init__(自身,上下文:上下文):
        '只记上下文。页面与页面会话在挂载时填'
        自身.上下文=上下文#槽登记表所在的那棵树
        自身.已死=False#页面连接已断，之后一切渲染直接返回，不再碰桥
        自身.宿主=None#这一页的登记表只读面。一页一个，不是栈
        自身.页面=None#挂载时记下，不读桥的窗口代理
        自身.页面会话=None#这一页的页面会话，挂载时建
        自身.根包裹=None#这一页的根包裹
        自身.当前会话标识=None#正在渲染的子树属于哪个会话
        自身.节点包裹表={}#节点对象到包裹，不挂在页面对象上
        自身.子槽包裹表=子槽索引()#主人身份加槽键到子槽包裹
        自身.在册=[]#尚未拆除的包裹，整页作废时按它收尾
        自身.事件登记=按身份查表()#实例到 [(事件名, 退订)]，页面作废时整表退
        自身.注入缓存=按身份查表()#条目到 {会话标识: 注入面}
        自身.槽注入缓存=按身份查表()#规格到 {'props':面}
        自身.工厂缓存=按身份查表()#定义者到 renderFactorySlot 入口
        自身.会话范围组件=None#一页一份的 SessionProvider，有会话子槽时才建

    ################################ 宿主与页面 ################################

    @staticmethod
    def 拒绝钩子名册(面:object,位置:str):
        '''注入面只许放服务对象、普通值与回调。

        浏览器时期留下的三种源形状一律拒收，因为它们都是把一个不存在的对端
        才需要的订阅句柄塞进份额：hooks 与 keyedHooks 名册、{'getSnapshot':…,'subscribe':…}
        字典、挂着 _subscribe 属性的可调用钩子。'''
        if isinstance(面,dict) is False:
            return
        for 键 in ('hooks','keyedHooks'):
            if 键 in 面:
                raise 槽组装错误(
                    位置+' 用了 '+键+' 隔间：份额直接给服务对象与事实名，不要钩子名册')
        for 键,值 in 面.items():
            if isinstance(值,dict) and ('getSnapshot' in 值 or 'subscribe' in 值):
                raise 槽组装错误(
                    位置+' 的份额"'+str(键)+'"是 getSnapshot/subscribe 源字典：'
                    '读改成服务方法，订阅改成事实名')
            if getattr(值,'_subscribe',None) is not None:
                raise 槽组装错误(
                    位置+' 的份额"'+str(键)+'"挂有 _subscribe 属性：'
                    '订阅是渲染器的事，组件只交事实名')

    @property
    def 当前宿主(自身)->槽位只读面:
        '这一页的登记表只读面。渲染树外取不到就抛'
        if 自身.宿主 is None:
            raise 槽组装错误('槽位机制在已安装的渲染树之外被调用')
        return 自身.宿主

    def 窗口(自身)->object|None:
        '这一页的窗口。还没挂页时为 None'
        if 自身.页面 is None:
            return None
        return 自身.页面.窗口

    @contextmanager
    def 在会话下(自身,会话标识:object):
        '临时把这棵子树标成某个会话，退出时还原'
        上一=自身.当前会话标识
        自身.当前会话标识=会话标识
        try:
            yield 会话标识
        finally:
            自身.当前会话标识=上一

    ################################ 事件登记 ################################

    def 登记事件(自身,实例:组件):
        '''按实例类上声明的 __监听事件__ 登记一次，事件到达时只刷新这个实例。

        声明是类属性，落地之后不会变，所以这里不需要任何比对。'''
        事件表=type(实例).__监听事件__
        if len(事件表)==0:
            return
        页=自身.页面会话
        if 页 is None:
            raise 槽组装错误(type(实例).__name__+' 还没有落在页面上，事件登记无处绑')
        项=[]
        for 名 in 事件表:
            if type(名) is not str or 名=='':
                raise 槽组装错误(
                    type(实例).__name__+' 的 __监听事件__ 里有一项不是事件名常量：'+repr(名))
            退=页.监听事实(名,实例.刷新)
            if 退 is not None:
                项.append((名,退))
        自身.事件登记.写(实例,项)

    def 退登记事件(自身,实例:object):
        '退掉这个实例的全部事件。重复调用是空操作'
        项=自身.事件登记.读(实例)
        if 项 is None:
            return
        for _名,退 in 项:
            退()
        自身.事件登记.忘(实例)

    ################################ 注入 ################################

    def 读条目注入(自身,条目:object,会话标识:object)->dict:
        '按声明把会话标识、动作与窗口传给 inject。同一会话的同一登记只跑一次'
        if isinstance(条目,dict) is False or 条目.get('inject') is None:
            return {}
        轴=自身.注入缓存.读(条目)
        if 轴 is None:
            轴={}
            自身.注入缓存.写(条目,轴)
        if 会话标识 in 轴:
            return 轴[会话标识]
        实参=(会话标识,None,自身.窗口())
        形参表=读签名(条目['inject'])
        位置形参=[
            形参 for 形参 in 形参表.parameters.values()
            if 形参.kind in (参数.POSITIONAL_ONLY,参数.POSITIONAL_OR_KEYWORD)
        ]
        可全给=any(形参.kind==参数.VAR_POSITIONAL for 形参 in 形参表.parameters.values())
        面=条目['inject'](*(实参 if 可全给 else 实参[:len(位置形参)]))
        if isinstance(面,dict) is False:
            面={}
        else:
            渲染会话.拒绝钩子名册(面,'槽"inject"')
        轴[会话标识]=面
        return 面

    def 读槽注入(自身,面:object)->dict:
        '槽规格的注入面收成 props。同一份面只收一次'
        if 面 is None:
            return {'props':{}}
        已存面=自身.槽注入缓存.读(面)
        if 已存面 is not None:
            return 已存面
        if isinstance(面,dict) is False:
            面={}
        else:
            渲染会话.拒绝钩子名册(面,'槽位规格的 inject')
        项={'props':面}
        自身.槽注入缓存.写(面,项)
        return 项

    ################################ 节点归属 ################################

    def 记下节点包裹(自身,节点:object,包裹:槽位包裹):
        '记下节点与包裹的对应，并把包裹入册。键是节点对象'
        自身.节点包裹表[节点]=包裹
        自身.在册.append(包裹)

    def 读节点包裹(自身,节点:object)->槽位包裹|None:
        '按节点对象找回包裹。不是页面节点就是没有'
        if 组件工具.是页面节点(节点) is False:
            return None
        return 自身.节点包裹表.get(节点)

    def 忘掉节点包裹(自身,包裹:槽位包裹):
        '盒已经不在页面上了，按节点找不回来，也从在册摘掉'
        if 包裹.盒 is not None:
            自身.节点包裹表.pop(包裹.盒,None)
        if 包裹 in 自身.在册:
            自身.在册.remove(包裹)

    def 拆除后代包裹(自身,节点:object):
        '先拆子树里的包裹，再拆这个节点自己的包裹'
        if 组件工具.是页面节点(节点) is False:
            return
        子列=[]
        子=getattr(节点,'firstChild',None)#桥值可能是 undefined，只能 == 判
        while 子 != None:
            子列.append(子)
            子=getattr(子,'nextSibling',None)
        for 项 in 子列:
            自身.拆除后代包裹(项)
        包裹=自身.读节点包裹(节点)
        if 包裹 is not None:
            包裹.拆除()

    ################################ 子槽包裹 ################################

    def 读子槽包裹(自身,主人身份:int,槽键:str)->子槽包裹|None:
        '同一主人下的同一槽键取回同一个包裹。已拆的不再复用'
        return 自身.子槽包裹表.读(主人身份,槽键)

    def 记子槽包裹(自身,主人身份:int,槽键:str,包裹:子槽包裹):
        '把新建的子槽包裹记进这一页'
        自身.子槽包裹表.记(主人身份,槽键,包裹)

    def 忘子槽包裹(自身,主人身份:int,槽键:str):
        '包裹拆掉后从表里摘掉'
        自身.子槽包裹表.忘(主人身份,槽键)

    ################################ 故障面 ################################

    def 画槽故障面(自身,包裹:槽位包裹,错误:object):
        '把一次槽位级失败画进它自己的盒子。故障面也画不出来时只留日志'
        if 自身.已死 or 包裹.盒 == None:
            return
        槽键=包裹.槽键 if 包裹.槽键 is not None else 'root'
        try:
            包裹.清盒()
            包裹.丢掉过期()#盒已清空，这一轮的实例一个都不留
            节点=故障面.建(自身,div,
                '这块界面没能显示','组件在绘制时出错，页面的其它部分仍可使用。',
                str(槽键),故障面.完整错误文本(错误),整页=(槽键=='root'))
            节点.setAttribute('data-slot-error',str(槽键))
            包裹.盒.追加子节点(节点)
            包裹.已画=True
        except 桥接服务异常:
            raise
        except Exception as 二次:
            自身.上下文.日志.错误('ui-renderer: 故障面绘制失败',二次)

    ################################ 整页收尾 ################################

    def 销毁全部(自身):
        '页面连接已断，节点全失效，整页实例一次拆完。此后不再碰桥'
        if 自身.已死:
            return
        自身.已死=True#先标记，拆除器里的桥调用会直接返回
        待拆=list(自身.在册)
        for 包裹 in 自身.在册:
            待拆.extend(包裹.实例表.values())
        自身.在册.clear()
        自身.节点包裹表.clear()
        自身.子槽包裹表.清空()
        自身.事件登记.清空()#页面都没了，退订已经没有意义
        for 值 in 待拆:
            拆=getattr(值,'拆除',None)
            if not callable(拆):
                continue
            try:
                拆()
            except 桥接服务异常:#节点已失效，这一项的服务调用已经没意义
                pass
            except Exception as 错误:#一项失败也要把其余拆完，否则脏监听留到下一页
                自身.上下文.日志.警告('ui-renderer: 页面拆除时有一项失败',错误)
        自身.根包裹=None
        自身.会话范围组件=None
        自身.宿主=None
        自身.当前会话标识=None
        if 自身.页面会话 is not None:
            自身.页面会话.页状态.clear()
        自身.页面会话=None
        自身.页面=None

    ################################ 工厂出现 ################################

    def 工厂槽(自身,定义者:object)->可调用:
        '每个定义者一个稳定的 renderFactorySlot。组件里同名出现靠它拿新实例'
        已有入口=自身.工厂缓存.读(定义者)
        if 已有入口 is not None:
            return 已有入口

        def 渲染工厂(名:object,属性:object=None,选项:object=None)->object|None:
            '画出这一次工厂出现。定义者由这一份闭包绑好'
            return 自身.安放工厂出现(None,名,属性,选项)
        渲染工厂.定义者=定义者#诊断用：这份入口是给哪个定义者的
        自身.工厂缓存.写(定义者,渲染工厂)
        return 渲染工厂

    def 安放工厂出现(自身,主人:object,名:object,属性:object,选项:object)->object|None:
        '''一次工厂出现。

        给了主人就记进主人的出现表，身份是名字加显式 key：同一组件里同名出现
        两次必须给 key，不给就两次拿到同一份。没给主人就是一次性出现。'''
        输入=属性 if isinstance(属性,dict) else {}
        键=(名,选项.get('key') if isinstance(选项,dict) else None)
        记录=主人._工厂出现表.get(键) if 主人 is not None else None
        定义=自身.当前宿主.读工厂(名)
        if 定义 is None:
            自身.撤一次出现(记录)
            if 主人 is not None:
                主人._工厂出现表.pop(键,None)
            return 页面节点工具.读组件根(选项.get('fallback') if isinstance(选项,dict) else None)
        if 记录 is not None and 记录.定义 is 定义:
            实例=记录.实例
            实例.属性=输入
            实例.刷新()
            return 实例.坑
        自身.撤一次出现(记录)
        实例=自身.计算一次出现(定义,输入,名)
        if 主人 is None:
            return 实例.坑
        主人._工厂出现表[键]=工厂记录(定义,实例)
        return 实例.坑

    def 计算一次出现(自身,定义:dict,输入:dict,名:object)->组件:
        '造出这一次工厂出现，交回实例'
        组件类=定义.get('component') if isinstance(定义,dict) else None
        if 组件类 is None:
            raise 槽组装错误('工厂"'+str(名)+'"没有组件')
        份额=组件呈现工具.备好份额(自身,组件类,输入,自身.页面会话)
        实例=组件类(份额)
        坑=组件呈现工具.新建坑(自身,span)
        实例.坑=坑
        组件呈现工具.装上子组件级联(自身,实例)#工厂组件也可能声明子组件，级联与安放路径必须是同一份
        自身.登记事件(实例)
        实例.刷新()
        return 实例

    def 撤一次出现(自身,记录:工厂记录|None):
        '撤下一份工厂出现。拆除路径尽力而为，单份失败记日志后继续'
        if 记录 is None:
            return
        坑=记录.实例.坑
        try:
            自身.退登记事件(记录.实例)
            记录.实例.拆除()
        except 桥接服务异常:
            raise
        except Exception as 错误:
            自身.上下文.日志.错误('ui-renderer: 工厂出现撤下失败',错误)
        try:
            if 组件工具.是页面节点(坑) and getattr(坑,'parentNode',None) != None:
                坑.remove()
        except Exception as 错误:
            自身.上下文.日志.错误('ui-renderer: 工厂出现的坑没能摘下',错误)
