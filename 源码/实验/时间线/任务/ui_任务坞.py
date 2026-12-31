'输入栏上的进度条。第一棵树出现时由父级决定要不要打开侧栏'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..动作.视图 import 查看状态变了,投影变了
lazy from ..外观.ui_图标 import 时间线图标
lazy from ..外观.ui_进度 import 进度视图
lazy from ..记录.校验视图 import 视图校验工具
lazy from ..样式_时间线 import 样式模块,所有样式

__all__=['任务坞']


class 任务坞(组件):
    '当前树的进度。点一下打开或收起侧栏'
    __样式表__=所有样式
    必需份额=('会话面','会话标识','toggleSidebar')
    __监听事件__=(投影变了,查看状态变了)

    @staticmethod
    def 当前树(视图:dict)->dict|None:
        '停靠条显示当前选中的树，没有选中就用最后一棵'
        标识=视图.get('activeTreeId')
        for 树 in 视图.get('trees') or []:
            if 树['id']==标识:
                return 树
        树表=视图.get('trees') or []
        if len(树表)==0:
            return None
        return 树表[-1]

    def 读视图(自身)->object|None:
        '这一会话的时间线投影视图。会话还没绑定就没有'
        绑定=自身.属性['会话面'].binding(自身.属性['会话标识'])
        if 绑定 is None:
            return None
        视图=绑定.session.projections.面('timeline').取快照()
        if not isinstance(视图,dict):
            return 视图
        return 视图校验工具.包装视图(视图)

    def 渲染(自身)->object:
        '没有树就不占高度，有树就画一条进度'
        视图=自身.读视图()
        树=None
        if isinstance(视图,dict) and len(视图.get('trees') or [])>0:
            树=任务坞.当前树(视图)
        if 树 is None:
            return div({'class':'timeline-dock','data-dsh-css':样式模块,'hidden':True})
        度量=进度视图.根进度(树['tasks'])

        def 点击_侧栏按钮(_事件:object=None):
            '交给外面切换侧栏'
            切换=自身.属性.get('toggleSidebar')
            if callable(切换):
                切换(True)

        return div({'class':'timeline-dock','data-dsh-css':样式模块,'data-current-tree':'true'},
            div({'class':'timeline-dock-bar','data-dsh-css':样式模块,'data-status':度量.状态},
                span({'class':'timeline-dock-title','data-dsh-css':样式模块},树['title']),
                div({'class':'timeline-progress','data-dsh-css':样式模块,'data-status':度量.状态},
                    span({},样式={'width':str(度量.进度*100)+'%'}),),
                span({'class':'timeline-dock-percent','data-dsh-css':样式模块},
                    进度视图.百分比文本(度量.进度,2)),
                button({
                    'type':'button',
                    'class':'timeline-dock-action',
                    'data-dsh-css':样式模块,
                    'aria-label':'打开任务树',
                    '被点击时':点击_侧栏按钮,
                },时间线图标(16)),))
