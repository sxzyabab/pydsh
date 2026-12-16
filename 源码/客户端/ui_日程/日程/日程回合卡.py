'回合尾列出这一回合创建的任务，并用目录判断是不是还在'
from pywebbridge.元素 import div
from ...ui_基础界面组件 import 组件
from .日程创建卡 import 日程创建卡
from .日程创建模型 import 日程创建卡模型
from .日程回合 import 创建工具
from ..样式_日程回合卡 import 样式模块,所有样式
from ..选择器.目录源 import 目录变了

__all__=['日程回合卡','样式模块','所有样式']

def 选出任务(属性):
    '用回合结束序号截断。没有结束序号就用业主自己的序号'
    回合=属性['turn']
    数据=回合['data'].get('schedule-created') if hasattr(回合.get('data'),'get') else None
    序号=属性['seq']
    结束=回合.get('end')
    if isinstance(结束,dict) and 'seq' in 结束:
        序号=结束['seq']
    if 数据 is None:
        return None
    留下=[项 for 项 in 数据.get('created',[]) if 项.get('seq',0)<=序号]
    if len(留下)==0:
        return None
    return 留下

class 日程回合卡(组件):
    '这一回合没创建任务就什么都不画'
    __样式表__=所有样式
    必需份额=('目录源',)
    __监听事件__=(目录变了,)#目录变了就刷新

    def __init__(自身,属性=None,**关键字参数):
        '只存已请求与请求序号'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.已请求=False
        自身.挂上请求=None

    def 子组件(自身):
        '这一回合创建出来的卡。标识用 callId，目录刷新不会换实例'
        创建=选出任务(自身.属性)
        if 创建 is None:
            return ()
        目录=自身.属性['目录源'].读快照()
        记录=自身.读记录(目录)
        声明=[]
        for 块 in 创建:
            任务=日程创建卡模型(块,创建工具)['task']
            卡片属性={
                'callId':块.get('callId'),
                'toolName':创建工具,
                'block':块,
                'openTaskDetail':自身.属性.get('openTaskDetail'),
            }
            if 任务 is not None and 记录 is not None:
                当前=None
                for 项 in 记录:
                    if 项.get('id')==任务['id']:
                        当前=项
                        break
                卡片属性['currentTask']=当前
            声明.append((str(块.get('callId')),日程创建卡,卡片属性))
        return tuple(声明)

    def 读记录(自身,目录):
        '目录在挂上之后成功读过，缺记录才算已删除'
        if not 自身.已请求:
            自身.挂上请求=目录.get('readRequest',0)
            自身.已请求=True
            自身.属性['onRetry'](自身.挂上请求)
        if 目录.get('settled') and 目录.get('readSettled',0)>自身.挂上请求:
            return 目录.get('records',[])
        return None

    def 渲染(自身):
        '创建卡列表。没有卡时留一个空容器，槽位那一格不变形'
        创建=选出任务(自身.属性)
        if 创建 is None:
            return div({'class':'list','data-dsh-css':样式模块})
        坑列=[]
        for 块 in 创建:
            坑=自身.取坑(str(块.get('callId')))
            if 坑 is not None:
                坑列.append(坑)
        return div({'class':'list','data-dsh-css':样式模块},*坑列)
