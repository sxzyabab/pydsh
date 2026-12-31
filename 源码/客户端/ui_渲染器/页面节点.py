'''页面节点与故障面：结果收成节点、节点归属、拆除，以及组件崩溃时的提示。

这一层只回答两件事：一个结果里到底有哪些真节点，以及这一格崩了画什么。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from traceback import format_exception as 格式化异常#完整栈上报
lazy from pywebbridge.元素 import details,div,pre,span,summary#锚点标签与故障面骨架
lazy from pywebbridge.异常 import 桥接服务异常#连接断开不能拿崩溃盒兜
lazy from ..ui_基础界面组件 import 组件工具#节点判定
lazy from .异常 import 槽组装错误#没有页面时装配失败
lazy from .样式_故障面 import 所有样式 as 故障面样式表#故障面的样式只在样式文件里
lazy from .样式_出口 import 所有样式 as 槽盒样式表#占位盒的样式只在样式文件里
if 仅类型检查:
    from .渲染会话 import 渲染会话

__all__=[
    '页面节点工具','故障面','槽错误边界',
]


class 页面节点工具:
    '页面节点的形状、归属与拆除：哪些结果算真节点，节点归谁，怎么放进去、怎么撤下'
    @staticmethod
    def 读文档(会话:渲染会话)->object:
        '这一页的文档。挂载时记下过一次，这里直接读，不再打桥'
        if 会话.页面会话 is None:#这一页还没挂上
            raise 槽组装错误('渲染没有页面')
        return 会话.页面会话._文档

    @staticmethod
    def 读组件根(值:object)->object|None:
        '页面节点用自身，组件实例用它的坑。其余一律没有'
        if 组件工具.是页面节点(值):
            return 值
        if 值 == None or type(值) in (str,int,float,bool,dict,list,tuple):
            return None#桥值可能是 undefined，读属性会远程往返
        坑=getattr(值,'坑',None)
        if 组件工具.是页面节点(坑):
            return 坑
        return None

    @staticmethod
    def 收集节点(结果:object)->list:
        '结果收成节点列表。真节点收成一项，组件实例收它的坑'
        if 结果 is None:
            return []
        if type(结果) in (list,tuple):
            节点列=[]
            for 项 in 结果:
                节点列.extend(页面节点工具.收集节点(项))
            return 节点列
        if 组件工具.是页面节点(结果):
            return [结果]
        坑=getattr(结果,'坑',None)
        if 组件工具.是页面节点(坑):
            return [坑]
        return []

    @staticmethod
    def 收集槽产出(结果:object)->list:
        '槽位产出收成页面节点列表。包装里只认 content、body 与 items'
        if 结果 is None:
            return []
        if type(结果) is dict:
            节点列=[]
            for 键 in ('content','body','items'):
                if 键 in 结果:
                    节点列.extend(页面节点工具.收集槽产出(结果[键]))
            return 节点列
        if type(结果) in (list,tuple):
            节点列=[]
            for 项 in 结果:
                节点列.extend(页面节点工具.收集槽产出(项))
            return 节点列
        return 页面节点工具.收集节点(结果)

    @staticmethod
    def 挂进(父:object,结果:object):
        '把结果的节点放进父节点。已经在里面就不动'
        if 父 == None or 结果 == None:#桥值可能是 undefined
            return
        if type(结果) in (list,tuple):
            for 项 in 结果:
                页面节点工具.挂进(父,项)
            return
        根=页面节点工具.读组件根(结果)
        if 根 is None:
            return
        if 根.parentNode != 父:#桥值可能是 undefined，只能 == 判
            父.追加子节点(根)

    @staticmethod
    def 建占位盒(会话:渲染会话,标签:可调用,属性:dict,子:object=None)->object:
        '建一个不占布局的包裹节点。显示方式由类名给出，不写内联样式。子已经是页面节点才挂'
        会话.页面会话.挂载样式(槽盒样式表)#同一标识这一页只插一次
        盒=会话.页面会话.创建元素(标签({'class':'占位盒',**属性}))
        页面节点工具.挂进(盒,子)
        return 盒

    @staticmethod
    def 锚标签(规格:object,声明内联:object)->可调用:
        '内联槽用 span，其余用 div。规格卸掉后沿用声明'
        if isinstance(规格,dict):
            return span if 规格.get('inline') else div
        return span if 声明内联 else div

    @staticmethod
    def 拆除对象(会话:渲染会话,值:object):
        '有拆除方法就调用。页面节点改走它的包裹'
        if type(值) in (list,tuple):
            for 项 in 值:
                页面节点工具.拆除对象(会话,项)
            return
        if 组件工具.是页面节点(值):
            包裹=会话.读节点包裹(值)
            if 包裹 is not None:
                包裹.拆除()
            return
        会话.退登记事件(值)
        拆=getattr(值,'拆除',None)
        if callable(拆):
            拆()

    @staticmethod
    def 包成页面安全回调(会话:渲染会话,回调:可调用)->可调用:
        '''页面断线后这一页整页作废，异常不落到触发方。

        返回值照原样交出，订阅要靠它拿退订函数。此后回调是空操作。'''
        def 受护回调(*位置参数:object)->object|None:
            if 会话.已死:#这一页已经拆过
                return None
            try:
                return 回调(*位置参数)
            except 桥接服务异常:#页面没了，回调它的人不该跟着崩
                会话.销毁全部()
        return 受护回调


class 故障面:
    '一块故障提示：完整错误文本，以及按槽锚点一次建成的整棵描述'
    @staticmethod
    def 完整错误文本(错误:object)->str:
        '异常的类型、消息与完整栈，含成因链。上报不得只给 str()'
        if not isinstance(错误,BaseException):
            return str(错误)
        return ''.join(格式化异常(type(错误),错误,错误.__traceback__))

    @staticmethod
    def 建(会话:渲染会话,标签:可调用,标题:str,说明:str,槽名:object=None,细节:object=None,整页:bool=False)->object:
        '画一块故障提示。标签沿用槽锚点，整棵描述一次建成'
        会话.页面会话.挂载样式(故障面样式表)
        题子=[标题]
        if 槽名 is not None:
            题子.append(span({'class':'故障槽'},槽名))
        文子=[
            div({'class':'故障题'},*题子),
            div({'class':'故障述'},说明),
        ]
        if 细节 is not None and 细节!='':
            文子.append(details({'class':'故障详'},
                summary({},'技术详情'),
                pre({'class':'故障原'},细节),
            ))
        根类='故障面 故障面_整页' if 整页 else '故障面'
        return 会话.页面会话.创建元素(标签({'class':根类,'role':'alert'},
            span({'class':'故障标','aria-hidden':'true'},'!'),
            div({'class':'故障文'},*文子),
        ))


class 槽错误边界:
    '条目崩溃只画这一格的故障面，同一槽的其余条目照常画。下一轮重试'
    def __init__(自身,会话:渲染会话,槽键:object,标签:可调用,条目错误时:可调用,子树:可调用,登记方:object=None):
        '记下槽、锚点标签、上报回调和登记方'
        自身.会话=会话#这一页的现场，文档与样式册都在上面
        自身.槽键=槽键#槽名
        自身.标签=标签#锚点标签
        自身.条目错误时=条目错误时#上报
        自身.子树=子树#画出子树
        自身.登记方=登记方#出错条目是谁登记的，报告里要能点名
        自身.失败=False#尚未失败
        自身.失败文=None#最近一次失败的完整报告
        自身.文档=None#文档

    def 崩溃盒(自身)->object|None:
        '数据区留下这次失败的说明。文档已失效时不建节点'
        if 自身.文档 is None:#页面没了，连崩溃面都建不出来
            return None
        try:
            节点=故障面.建(自身.会话,自身.标签,
                '这块界面没能显示','组件在绘制时出错，页面的其它部分仍可使用。',
                str(自身.槽键),自身.失败文)
            节点.setAttribute('data-slot-error',str(自身.槽键))#保留诊断锚点
            return 节点
        except 桥接服务异常:#页面没了，连崩溃面都建不出来
            raise#上抛，由会话层整页销毁

    def 画(自身,文档:object)->object|None:
        '成功返回子树，失败返回崩溃元素'
        自身.文档=文档
        if 自身.失败:
            return 自身.崩溃盒()
        try:
            return 自身.子树()
        except 桥接服务异常:#连接已断，崩溃盒也要建节点，再兜就是死循环
            raise
        except Exception as 错误:#条目崩溃。装配错误也只坏这一块
            自身.会话.上下文.日志.错误(
                'ui-renderer: 槽条目在最末层兜底失败 slot='+str(自身.槽键)
                +' registrant='+str(自身.登记方),错误)
            自身.失败=True
            自身.失败文=故障面.完整错误文本(错误)#完整报告：类型、消息与整条栈
            自身.条目错误时(错误)#上报，其余格子继续画
            return 自身.崩溃盒()
