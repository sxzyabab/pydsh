'右侧栏里的时间线。任务树和报告都从会话投影读'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,option,select,span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..动作.ui_树转移 import 树转移视图
lazy from ..动作.视图 import 草稿状态,查看状态变了,投影变了
lazy from ..记录.记录 import 记录工具
lazy from ..记录.校验视图 import 视图校验工具
lazy from ..外观.ui_图标 import 时间线图标
lazy from ..外观.ui_进度 import 进度视图
lazy from ..任务.ui_任务树 import 任务树视图
lazy from ..任务.ui_任务动作 import 任务动作视图
lazy from ..任务.ui_任务历史 import 任务历史视图
lazy from ..详情.ui_详情头 import 详情头视图
lazy from ..详情.ui_详情正文 import 详情正文视图
lazy from ..详情.ui_报告详情 import 报告详情视图
lazy from ..详情.ui_讨论 import 讨论视图
lazy from ..时间.ui_日程 import 日程视图
lazy from ..样式_时间线 import 样式模块,所有样式
if 仅类型检查:
    from ..动作.视图 import 视图状态

__all__=['时间线面板']


class 空态块(div):
    '时间线里的一句空态说明'
    def __init__(自身,文本:str):
        '只有文字不同'
        super().__init__({'class':'timeline-empty','data-dsh-css':样式模块},文本)


class 任务树区(div):
    '任务页里选树、总览和任务树的一块'
    def __init__(自身,*子节点:object):
        '块内随这一轮数据变，调用方给全部子节点'
        super().__init__({'class':'timeline-task-tree','data-dsh-css':样式模块},*子节点)


class 详情页(div):
    '任务或报告的详情页'
    def __init__(自身,*子节点:object):
        '两条详情路径共用这个外壳'
        super().__init__({'class':'timeline-detail-page','data-dsh-css':样式模块},*子节点)


class 页签钮(button):
    '任务树与报告两个页签'
    def __init__(自身,文字:str,数量:int,选中:bool,按下:可调用):
        '计数跟在页签名后面'
        super().__init__({
            'type':'button',
            'role':'tab',
            'aria-selected':'true' if 选中 else 'false',
            '被点击时':按下,
        },文字+' ',span({'class':'timeline-tab-count','data-dsh-css':样式模块},str(数量)))


class 时间线面板(组件):
    '一个会话的任务树和报告'
    __样式表__=所有样式
    需要页面能力=True#导入导出要文件读取、确认与下载
    需要真节点=True#导入导出要 FileReader、确认框与下载锚点，都得碰这一页的窗口
    必需份额=('会话面','会话标识','存储')
    __监听事件__=(投影变了,查看状态变了)

    @staticmethod
    def 读视图(面板:时间线面板)->object|None:
        '当前投影视图'
        绑定=面板.属性['会话面'].binding(面板.属性['会话标识'])
        if 绑定 is None:
            return None
        视图=绑定.session.projections.面('timeline').取快照()
        if not isinstance(视图,dict):
            return 视图
        return 视图校验工具.包装视图(视图)

    @staticmethod
    def 获取状态(面板:时间线面板)->视图状态:
        '这一轮的查看状态'
        return 面板.属性['存储'].读快照()

    @staticmethod
    def 获取当前详情(状态:视图状态)->dict|None:
        '当前页最上面的一条详情'
        页=状态.当前页 or 'tasks'
        表=状态.详情.get(页) or []
        if len(表)==0:
            return None
        return 表[-1]['target']

    @staticmethod
    def 选中树(视图:object,状态:视图状态)->dict|None:
        '查看状态里的树优先，否则用投影里选中的'
        if not isinstance(视图,dict):
            return None
        标识=状态.任务树 or 视图.get('activeTreeId')
        for 树 in 视图.get('trees') or []:
            if 树['id']==标识:
                return 树
        树表=视图.get('trees') or []
        if len(树表)==0:
            return None
        return 树表[-1]

    @staticmethod
    def 页签(状态:视图状态,视图:dict,改:可调用)->object:
        '任务树和报告两个页'
        钮列=[]
        当前页=状态.当前页
        for 键,文字,数量 in (
            ('tasks','任务树',len(视图.get('trees') or [])),
            ('timeline','报告',len(视图.get('reports') or [])),
        ):
            def 点击_页签(_事件:object=None,页:str=键):
                '切换页并清掉这一页的详情'
                改({'当前页':页})

            钮列.append(页签钮(文字,数量,当前页==键,点击_页签))
        return div({'class':'timeline-tabs','data-dsh-css':样式模块,'role':'tablist'},*钮列)

    @staticmethod
    def 任务页列表(视图:dict,状态:视图状态,面板:时间线面板)->object:
        '树选择、总进度、任务树和导入导出'
        树表=视图.get('trees') or []
        能力=面板.属性['页面能力']
        窗口=面板.属性['window']
        if len(树表)==0:
            return 任务树区(
                空态块('还没有任务树'),
                树转移视图.生成(
                    None,[],面板.属性['会话标识'],面板.属性.get('requests'),面板.刷新,能力,窗口,
                ),)
        树=时间线面板.选中树(视图,状态)
        项列=[]
        for 项 in 树表:
            项属性={'value':项['id']}
            if 树 is not None and 项['id']==树['id']:
                项属性['selected']=True
            项列.append(option(项属性,项['title']))

        def 换树(事件:object=None):
            '换一棵树看'
            目标=getattr(事件,'target',None)
            if 目标 is None:
                return
            面板._改({'任务树':getattr(目标,'value',None)})

        选择=select({'aria-label':'选择任务树','已变更时':换树},*项列)
        if 树 is None:
            return 任务树区(选择)
        度量=进度视图.根进度(树['tasks'])
        小数=2
        设置=面板.属性.get('decimals')
        if isinstance(设置,int):
            小数=设置
        折叠=set((状态.折叠 or {}).get(树['id']) or [])
        return 任务树区(
            选择,
            div({'class':'timeline-overview','data-dsh-css':样式模块,'data-status':度量.状态},
                树['title']+' '+进度视图.百分比文本(度量.进度,小数)),
            任务树视图.生成(树,折叠,None,面板._打开任务,小数),
            树转移视图.生成(
                树,视图.get('annotations') or [],面板.属性['会话标识'],
                面板.属性.get('requests'),面板.刷新,能力,面板.属性['window'],
            ),
            div({'class':'timeline-muted','data-dsh-css':样式模块},'把需要多步完成的任务交给智能体，它会在这里列出任务和进度；简单回复不会建任务树'),)

    @staticmethod
    def 任务页(视图:dict,详情:dict,状态:视图状态,面板:时间线面板,锚:int|None)->object:
        '一条任务的详情、控制和讨论'
        树=None
        任务=None
        for 项 in 视图.get('trees') or []:
            if 项['id']==详情['tree']:
                树=项
                break
        if 树 is not None:
            for 项 in 树['tasks']:
                if 项.标识==详情['task']:
                    任务=项
                    break
        if 任务 is None:
            return 空态块('此任务树已不可用')

        def 返回(_事件:object=None):
            '回到任务列表'
            当前=时间线面板.获取状态(面板)
            面板._改({'详情':{
                'tasks':[],
                'timeline':当前.详情.get('timeline') or [],
            }})

        def 发送(意图:str):
            '暂停或继续这一条'
            请求=面板.属性.get('requests')
            if 请求 is None:
                return
            请求.发送控制(面板.属性['会话标识'],{
                'action':意图,
                'tree':{'id':树['id'],'title':树['title']},
                'task':{'id':任务.标识,'title':任务.标题},
            })
            面板.刷新()

        def 改优先级(优先级:str|None):
            '写用户优先级'
            请求=面板.属性.get('requests')
            if 请求 is None:
                return
            请求.设置优先级(面板.属性['会话标识'],{
                'tree':树['id'],'task':任务.标识,'priority':优先级,
            })
            面板.刷新()

        相关=[]
        for 批注 in 视图.get('annotations') or []:
            目标=批注.目标
            if 目标.种类=='task' and 目标.树==树['id'] and 目标.任务==任务.标识:
                相关.append(批注)
        草稿键=树['id']+':'+任务.标识
        草稿=(状态.草稿表 or {}).get(草稿键)
        if 草稿 is None:
            草稿=草稿状态()
        子节点=[
            详情头视图.生成(任务.标题,返回),
            详情正文视图.任务(任务,2),
            任务动作视图.生成(任务.优先级,发送,改优先级),
            任务历史视图.生成(任务,锚),
            讨论视图.列表(相关),
        ]
        if 草稿.打开:
            def 变更(补丁:dict):
                '更新这份草稿'
                中补丁={}
                for 名,值 in 补丁.items():
                    if 名 in 时间线面板.草稿字段:
                        中补丁[时间线面板.草稿字段[名]]=值
                面板.属性['存储'].草稿(草稿键,中补丁)

            def 发送讨论(_事件:object=None):
                '保存并尽量通知智能体'
                请求=面板.属性.get('requests')
                if 请求 is None:
                    return
                当前=(时间线面板.获取状态(面板).草稿表 or {}).get(草稿键)
                if 当前 is None:
                    当前=草稿状态()
                请求.讨论(面板.属性['会话标识'],{
                    'id':当前.标识 or 记录工具.新建标识('note'),
                    'target':{'kind':'task','tree':树['id'],'task':任务.标识},
                    'text':当前.文本 or '',
                })
                变更({'open':False,'text':''})

            子节点.append(讨论视图.编辑({'text':草稿.文本,'busy':草稿.忙碌},变更,发送讨论))
        else:
            def 打开草稿(_事件:object=None):
                '展开讨论编辑'
                面板.属性['存储'].草稿(草稿键,{'打开':True})

            子节点.append(button({'type':'button','被点击时':打开草稿},'讨论'))
        return 详情页(*子节点)

    @staticmethod
    def 报告页(视图:dict,详情:dict,面板:时间线面板)->object:
        '一份报告'
        报告=None
        for 项 in 视图.get('reports') or []:
            if 项.标识==详情['report']:
                报告=项
                break
        if 报告 is None:
            return 空态块('请在时间线中选择任务或报告，打开其详情')

        def 返回(_事件:object=None):
            '回到时间轴'
            面板._改({'详情':{
                'tasks':时间线面板.获取状态(面板).详情.get('tasks') or [],
                'timeline':[],
            }})

        首句=''
        if len(报告.摘要.进展)>0:
            首句=报告.摘要.进展[0]
        return 详情页(
            详情头视图.生成(首句 or '报告',返回),
            报告详情视图.生成(报告,视图.get('reports') or [],面板._打开报告),)

    草稿字段={'open':'打开','text':'文本','busy':'忙碌','id':'标识','messageKey':'提示键'}

    def 渲染(自身)->object:
        '页头、页签与当前页。整块的类与样式挂在根上'
        视图=时间线面板.读视图(自身)
        状态=时间线面板.获取状态(自身)
        详情=时间线面板.获取当前详情(状态)
        页名=状态.当前页
        是任务=详情 is not None and 详情['kind']=='task'
        是报告=详情 is not None and 详情['kind']=='report'
        锚=None
        if 是任务:
            锚=状态.当前毫秒
        elif not 是报告 and 页名=='timeline':
            锚=状态.当前毫秒
        页头=div({'class':'timeline-panel-header','data-dsh-css':样式模块},
            div({},时间线图标(16),span({},'时间线')),)
        根属性={'class':'dsh-timeline','data-dsh-css':样式模块}
        if not isinstance(视图,dict):
            return div(根属性,页头,空态块('正在加载时间线…'))
        子节点=[页头,时间线面板.页签(状态,视图,自身._改)]
        if 视图.get('error'):
            子节点.append(div({'class':'timeline-error','data-dsh-css':样式模块},视图['error']))
        if 是任务:
            子节点.append(时间线面板.任务页(视图,详情,状态,自身,锚))
        elif 是报告:
            子节点.append(时间线面板.报告页(视图,详情,自身))
        elif 页名=='timeline':
            子节点.append(日程视图.生成(
                视图['reports'],锚,状态.缩放,状态.层级,
                自身._打开报告,锚,
            ))
        else:
            子节点.append(时间线面板.任务页列表(视图,状态,自身))
        return div(根属性,*子节点)

    def _改(自身,补丁:dict):
        '写查看状态。广播会让订阅方刷新'
        自身.属性['存储'].更新(补丁)

    def _打开任务(自身,标识:str,是折叠:bool):
        '折叠组，或打开任务详情'
        if 是折叠:
            树=时间线面板.选中树(时间线面板.读视图(自身),时间线面板.获取状态(自身))
            if 树 is not None:
                自身.属性['存储'].折叠(树['id'],标识)
            return
        树=时间线面板.选中树(时间线面板.读视图(自身),时间线面板.获取状态(自身))
        if 树 is None:
            return
        自身._改({'详情':{'tasks':[{
            'target':{'kind':'task','tree':树['id'],'task':标识},
        }],'timeline':时间线面板.获取状态(自身).详情.get('timeline') or []}})

    def _打开报告(自身,标识:str):
        '打开报告详情'
        自身._改({'当前页':'timeline','详情':{
            'tasks':时间线面板.获取状态(自身).详情.get('tasks') or [],
            'timeline':[{'target':{'kind':'report','report':标识}}],
        }})
