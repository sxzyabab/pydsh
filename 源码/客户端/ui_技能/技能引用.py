'技能引用方框。能不能点由这一条会话注入的预览动作决定'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ..ui_基础界面组件 import 引用方框
lazy from ..ui_基础界面组件 import 组件

__all__=['技能引用']


class 技能引用(组件):
    '画出 /名字。预览不保证一定打开'
    必需份额=('node','raw','interactive','openSkill')

    def 面(自身)->dict:
        '引用方框外观、标签与标题。可点时接上预览'
        属性=自身.属性
        名称=属性['node']['data']['name']
        原文=属性['raw']
        材料={
            'appearance':'skill',
            'label':'/'+名称,
            'title':'' if 原文 is None else str(原文),
        }
        if 属性['interactive'] is True:
            材料['onActivate']=自身.激活
        return 材料

    def 激活(自身):
        '预览这个已确认的名字。名称每轮从份额现读'
        自身.属性['openSkill'](自身.属性['node']['data']['name'])

    def 子组件(自身)->tuple:
        '一只引用方框。标签、标题或可点性变了就换一只新的'
        材料=自身.面()
        标识='引用:'+材料['label']+':'+材料['title']+':'+str('onActivate' in 材料)
        return ((标识,引用方框,材料),)

    def 渲染(自身)->object:
        '引用方框坑，外层不占布局'
        材料=自身.面()
        标识='引用:'+材料['label']+':'+材料['title']+':'+str('onActivate' in 材料)
        坑=自身.取坑(标识)
        if 坑 is None:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},坑)
