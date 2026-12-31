'一个角色的字体列表。失焦或回车后规范化再写入，空串恢复内置栈'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 受控输入规格,受控输入
lazy from ..ui_基础界面组件 import 组件
lazy from .主题设置 import 主题设置工具
lazy from .样式_字号行 import 样式模块,所有样式 as 字号行样式
lazy from .样式_字体族行 import 所有样式 as 字体族行样式

__all__=['字体族行','所有样式','字体设置变了']

所有样式=[*字号行样式,*字体族行样式]

字体设置变了='ui-theme/font-changed'#由 装配.字体存储 同步后广播

输入样式模块='输入'#输入行组件自己的样式模块名，本行的输入框借它的规则


class 字体族行(组件):
    '一个角色的字体列表。失焦或回车后规范化再写入，空串恢复内置栈'
    __样式表__=所有样式
    必需份额=('字体','role','setFontFamily')
    __监听事件__=(字体设置变了,)

    def 读当前(自身)->str:
        '这一行要显示的已存字体列表'
        角色=自身.属性['role']
        return 自身.属性['字体'].读快照().字体族表[角色]

    def 渲染(自身)->object:
        '左侧标题说明，右侧输入框'
        角色=自身.属性['role']
        if 角色=='code':
            标题='代码字体'
            说明='用于代码块、行内代码与工具输出。多个字体用逗号分隔，留空使用默认字体'
        elif 角色=='terminal':
            标题='终端字体'
            说明='用于侧栏终端。多个字体用逗号分隔，留空使用默认字体'
        else:
            标题='正文字体'
            说明='用于界面与会话正文。多个字体用逗号分隔，留空使用默认字体'
        框规格=受控输入规格(
            文本=自身.读当前(),
            类名='输入框',
            占位='默认',
            无障碍名=标题,
            附加属性={
                'data-dsh-css':输入样式模块,
                'spellCheck':'false',
                'autoComplete':'off',
                '失焦时':自身.失焦,
                '键按下时':自身.按下,
            },
        )
        return div({'class':'row','data-dsh-css':样式模块},
            div({'class':'rowText','data-dsh-css':样式模块},
                div({'class':'title','data-dsh-css':样式模块},标题),
                div({'class':'desc','data-dsh-css':样式模块},说明),
            ),
            div({'class':'输入 field','data-dsh-css':输入样式模块},
                受控输入(框规格),
            ),
        )

    def 失焦(自身,事件:object):
        '规范化后写入。空串恢复内置栈'
        输入框=事件.currentTarget
        输入框.value=主题设置工具.规范化字体族(输入框.value)
        自身.属性['setFontFamily'](输入框.value)

    def 按下(自身,事件:object):
        '组合输入不提交；回车让输入框失焦'
        if 事件.isComposing or 事件.keyCode==229:
            return
        if 事件.key=='Enter':
            事件.currentTarget.blur()
