'右栏里一条任务的正文。导航丢了就用上次绑定'
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import div,h3
from ...ui_基础界面组件 import 组件
from ..选择器.目录反馈 import 目录反馈
from ..任务.任务详情面板 import 任务详情
from ..任务.任务详情控制器 import 任务详情控制器
from ..任务.任务标签目标 import 用任务标签目标
from ..任务.任务管理图标 import 画时钟描述
from ..选择器.目录源 import 目录变了
from ...ui_侧边栏_右侧 import 页签变了
from ..样式_任务管理页 import 样式模块,所有样式

__all__=['日程任务标签','样式模块','所有样式']


@数据类(frozen=True)
class 任务标签基线:
    '目录修订与当时的读取请求号。整份替换'
    修订:object
    请求:object


@数据类(frozen=True)
class 任务标签本轮:
    '这一轮标签正文要的已答、快照、任务、页与目录'
    已答:bool
    快照:object
    任务:object
    当前页签:object
    目录:object


class 日程任务标签(组件):
    '有任务就画详情。读完仍没有就说任务已不可用'
    __样式表__=所有样式
    必需份额=('页签','目录源')
    __监听事件__=(页签变了,目录变了)#签或目录变了就刷新

    def __init__(自身,属性=None,**关键字参数):
        '只存控制器的草稿、基线与已写导航'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.控制=任务详情控制器()
        自身.基线=None
        自身.已写=None
        自身.本轮=None

    def 子组件(自身):
        '有任务才有详情。这一轮的快照在这里算一次，渲染直接复用'
        自身.本轮=自身.读本轮()
        任务=自身.本轮.任务
        if 任务 is None:
            return ()
        详情属性=dict(自身.本轮.快照['props'])
        详情属性['task']=任务
        详情属性['authoritative']=自身.本轮.快照['record'] is not None
        详情属性['onDeleted']=自身.关掉(自身.本轮.当前页签)
        详情属性['withinSession']=自身.属性.get('sessionId')
        return (('详情',任务详情,详情属性),)

    def 读本轮(自身):
        '导航优先。恢复的页用绑定，读完丢掉不配的条目'
        属性=自身.属性
        信息=属性['页签'].读()
        页=信息['tab']
        解析=用任务标签目标(属性['sessionId'],页,属性['taskBindings'])
        目录=属性['目录源'].读快照()
        修订=页.get('navigation',{}).get('revision') if 解析.已导航 else None
        if 自身.基线 is None or 自身.基线.修订!=修订:
            自身.基线=任务标签基线(修订=修订,请求=目录.get('readRequest',0))
        已答=目录.get('settled') and 目录.get('readSettled',0)>自身.基线.请求
        参数=解析.参数
        快照=自身.控制.快照(属性,目录,None if 参数 is None else 参数.get('id'))
        任务=快照['task']
        if 任务 is None and not 已答:
            属性['onRetry'](自身.基线.请求)
        if 解析.导航 is not None and 自身.已写!=解析.导航:
            属性['taskBindings'].写入(属性['sessionId'],{'id':页['id'],'kind':页['kind'],'contentId':页['contentId']},解析.导航)
            自身.已写=解析.导航
        if 解析.已恢复 is not None and (not 解析.已导航) and 已答 and 快照['record'] is None:
            属性['taskBindings'].忘记(属性['sessionId'],{'id':页['id'],'kind':页['kind'],'contentId':页['contentId']})
        return 任务标签本轮(已答=已答,快照=快照,任务=任务,当前页签=页,目录=目录)

    def 渲染(自身):
        '标签正文。没有任务时是待定反馈或已不可用的一句'
        本轮=自身.本轮
        任务=本轮.任务
        if 任务 is not None:
            坑=自身.取坑('详情')
            return div({'class':'tabBody','data-dsh-css':样式模块},*([坑] if 坑 is not None else []))
        if 本轮.已答:
            return div({
                'class':'tabBody',
                'data-dsh-css':样式模块,
            },div({
                'class':'empty',
                'data-dsh-css':样式模块,
                'role':'status',
            },画时钟描述(24),h3({},'任务已不可用，可能已被删除')))
        待定=本轮.目录.get('status')=='ready' and not 本轮.已答
        return div({'class':'tabBody','data-dsh-css':样式模块},
            目录反馈('loading' if 待定 else 本轮.目录.get('status'),False,自身.属性.get('onRetry')))

    def 关掉(自身,页):
        '删掉之后关掉这一页'
        def 关闭():
            '这一页的动作'
            页['actions']['close']()
        return 关闭
