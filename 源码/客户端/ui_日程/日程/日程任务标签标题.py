'右栏任务页标签：时钟加存下的标题。目录还没有这一行时用任务详情'
from pywebbridge.元素 import span
from .日程格式 import 任务名
from ..任务.任务标签目标 import 用任务标签目标
from ..任务.任务管理图标 import 画时钟描述
from ..选择器.目录源 import 目录变了
from ...ui_侧边栏_右侧 import 页签变了
from ..样式_任务管理页 import 样式模块,所有样式
from ...ui_基础界面组件 import 组件

__all__=['日程任务标签标题','样式模块','所有样式']

class 日程任务标签标题(组件):
    '时钟在前，后面是任务标题或任务详情'
    __样式表__=所有样式
    必需份额=('页签','目录源')
    __监听事件__=(页签变了,目录变了)#签或目录变了就刷新

    def 渲染(自身):
        '目录里有这条就用任务名，否则用任务详情。根不产生额外盒子'
        属性=自身.属性
        信息=属性['页签'].读()
        页=信息['tab']
        解析=用任务标签目标(属性['sessionId'],页,属性['taskBindings'])
        记录列=属性['目录源'].读快照()['records']
        记录=None
        if 解析.参数 is not None:
            for 项 in 记录列:
                if 项.get('id')==解析.参数['id']:
                    记录=项
                    break
        字='任务详情' if 记录 is None else 任务名(记录)
        return span({'style':'display:contents','data-dsh-css':样式模块},
            画时钟描述(16,'tabTitleIcon'),span({},字))
