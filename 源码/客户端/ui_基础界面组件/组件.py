'''一次渲染算出一棵描述，刷新时整棵换上自己的根。
坑由槽位系统管，组件只声明要听的事件，不建树也不订页面。'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import 元素
lazy from .异常 import 基础界面错误
if 仅类型检查:
    from pywebbridge import JavaScript对象

__all__=[
    '组件','组件缺根错误','组件工具',
]


class 组件缺根错误(基础界面错误):
    '组件还没有坑就被要求刷新。坑只能由槽位系统给'


class 组件:
    '渲染一棵描述后整棵换上。坑和根由渲染器填'
    #样式首轮入页；监听只刷本实例；份额按名校验；能力给窄门面；真节点给window；会话留子槽
    __样式表__=[]
    __监听事件__=()
    必需份额=()
    需要页面能力=False
    需要真节点=False
    需要渲染会话=False

    def __init__(自身,属性:dict):
        '份额记在属性上。坑跨轮留，根每轮换'
        #构建错误留给调用方记日志；工厂表和子坑表由渲染器填、撤
        自身.属性=dict(属性)
        自身.坑=None
        自身.根=None
        自身.构建错误=None
        自身._工厂出现表={}
        自身._子坑表={}

    def 渲染(自身)->元素:
        '子类返回这一轮的描述。必须是单个元素描述，不许是列表'
        raise NotImplementedError(type(自身).__name__+' 没有实现 渲染')

    def 刷新(自身):
        '''把这一轮的 渲染 结果换上去。只由渲染器调用。

        首轮挂进坑，此后整棵换自己。两条都是一次往返。'''
        坑=自身.坑
        if 坑 == None:
            raise 组件缺根错误(type(自身).__name__+' 还没有坑：刷新只能由渲染器发起')
        描述=自身.渲染()
        组件工具.单一节点(描述,type(自身).__name__)
        if 自身.根 == None:
            结果=坑.追加子节点(描述)
        else:
            结果=自身.根.替换自己(描述)
        自身.根=结果

    def 拆除(自身):
        '放掉根与坑的引用。页面上的节点由槽位系统摘'
        自身.根=None
        自身.坑=None

    def 子组件(自身)->tuple:
        '这一轮交给渲染器安放的子组件。每项是 标识、组件类、属性 三元组'
        return ()

    def 取坑(自身,标识:str)->JavaScript对象|None:
        '父组件在 渲染 里放子组件坑的位置。渲染器还没为它建坑时是 None'
        return 自身._子坑表.get(标识)


class 组件工具:
    '渲染结果的形态检查，以及份额与页面对象的边界处理'
    @staticmethod
    def 单一节点(描述:object,组件名:str):
        '渲染只能交一棵描述。列表与空值都是第二种形态，当场失败'
        if 描述 == None:
            raise 基础界面错误(
                组件名+' 的 渲染 返回了空。要空内容就交一个空元素')
        if type(描述) in (list,tuple):
            raise 基础界面错误(
                组件名+' 的 渲染 返回了'+type(描述).__name__+
                '。渲染只交一棵描述，多个块由数据自己组织成一棵')

    @staticmethod
    def 是页面节点(值:object)->bool:
        '桥上的页面对象，排除元素描述。不读实例属性，避免打到页面'
        if 值 == None:#undefined 与 None 都算缺席
            return False
        if type(值) in (str,int,float,bool,dict,list,tuple):
            return False
        #元素描述（含 text）都继承 元素，它们还没交给桥，不是页面节点
        #不能只看 元素标识：text 的 元素标识 是 None，会被误判成节点
        #也不能用 isinstance：桥对象的 isinstance 会读 __class__，那是一次远程读取
        类=type(值)
        while 类 is not None:
            if 类 is 元素:
                return False
            类=类.__base__
        return type(值).__module__.startswith('pywebbridge')

    @staticmethod
    def 摘页面键(属性:object)->object:
        '组件拿不到页面。份额里把页面相关的键摘掉，组件连变相接触的机会都没有'
        if not isinstance(属性,dict):
            return 属性
        干净={}
        for 键,值 in 属性.items():
            if 键 in ('页面','渲染会话','window','窗口'):
                continue
            干净[键]=值
        return 干净
