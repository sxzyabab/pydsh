from __future__ import annotations
lazy from pywebbridge.元素 import span,text
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_侧边栏_右侧 import 页签变了
lazy from ..浏览器.浏览器持久化 import 导航工具
lazy from ..定义 import 导航变了
lazy from .浏览器呈现形式 import 样式模块,所有样式

__all__=['浏览器标题']


class 浏览器标题(组件):
    '地球图标和当前主机名。没有主机名时用签上原来的标题'
    __样式表__=所有样式
    必需份额=('页签',)
    __监听事件__=(页签变了,导航变了)#页签或导航记录变了就重读

    def 渲染(自身)->object:
        '地球图标与标题文字。根不占布局，标题行不该撑开标签'
        信息=自身.属性['页签'].读()
        签=信息['tab']
        浏览器存储=自身.属性.get('浏览器存储')

        def 取条目(状态:object)->dict|None:
            '这一签当前地址'
            按签=状态.get('byTab') if isinstance(状态,dict) else None
            if not isinstance(按签,dict):
                return None
            return 导航工具.当前浏览器目标(按签.get(签['id']))

        条目=取条目(浏览器存储.读快照()) if 浏览器存储 is not None else None
        标题=签.get('title') if isinstance(签,dict) else ''
        if 条目 is not None and 条目.get('title') is not None:
            标题=条目['title']
        字='' if 标题 is None else str(标题)
        图=具名图标.地球14({'class':'titleIcon'})
        图.属性['data-dsh-css']=样式模块#图标构造器不转交模块属性，间距选择器要落在图标自己身上
        return span({'style':'display:contents'},图,span({},text(字)))
