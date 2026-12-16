'侧栏插件入口的字形'
from ..ui_基础界面组件 import 图标Cordis插件14
from ..ui_基础界面组件 import 组件

__all__=['插件面板图标']


class 插件面板图标(组件):
    '按钮、标签和选中态由侧栏拥有'

    def 渲染(自身):
        '根就是那枚字形，不占布局的那一层由侧栏那一行自己承担'
        属性={}
        if 'size' in 自身.属性:
            属性['size']=自身.属性['size']
        return 图标Cordis插件14(属性)
