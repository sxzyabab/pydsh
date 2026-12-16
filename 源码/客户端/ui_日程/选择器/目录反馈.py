'列表、详情和任务页共用的加载与失败状态'
from pywebbridge.元素 import div,p,span
from ...ui_基础界面组件 import 状态点标记
from ...ui_基础界面组件 import 按钮
from ...ui_基础界面组件 import 图标警告16
from ..样式_任务管理页 import 样式模块,所有样式

__all__=['目录反馈','空态块','样式模块','所有样式']


class 空态块(div):
    '空面板的外壳。内容由调用方给，读屏角色与名字可选'
    def __init__(自身,*子,说明=None,读屏='status'):
        属性={'class':'empty','data-dsh-css':样式模块}
        if 读屏 is not None:
            属性['role']=读屏
        if 说明 is not None:
            属性['aria-label']=说明
        super().__init__(属性,*子)


class 目录反馈(span):
    '按目录状态交一段空面板或失败提示。外壳不占布局，已挂上内容时加载态不出现'
    def __init__(自身,状态,有内容,重试=None):
        '状态取自目录快照，有内容表示列表已经画出一批行'
        子=[]
        if 状态=='loading' and 有内容 is not True:
            子.append(空态块(状态点标记(状态='ongoing'),说明='正在加载任务…'))
        if 状态=='error':
            if 有内容 is True:
                子.append(div({
                    'class':'notice',
                    'data-dsh-css':样式模块,
                },
                    p({'role':'alert'},'无法加载任务'),
                    按钮('重试',变体='outline',尺寸='sm',按下=重试),
                ))
            else:
                子.append(空态块(
                    图标警告16({'size':24,'class':'emptyGlyph'}),
                    p({
                        'role':'alert',
                        'class':'emptyTitle',
                        'data-dsh-css':样式模块,
                    },'无法加载任务'),
                    按钮('重试',变体='outline',附加类='emptyAction',按下=重试),
                    读屏=None,
                ))
        super().__init__({'style':'display:contents'},*子)
