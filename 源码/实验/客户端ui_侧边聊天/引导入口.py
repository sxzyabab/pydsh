'右栏开始页上的侧边对话入口卡片：点一下就用当前会话分一场侧边对话，并替换这张签'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,span,text
lazy from ...客户端.ui_基础界面组件 import 快捷键组,组件,path,svg
lazy from .样式_侧边聊天 import 样式模块,所有样式

__all__=['侧边对话引导入口','对话气泡字形']

快捷标识='sidechat.new'#快捷键身份，保持原文


def 对话气泡字形(尺寸:object,类名:str|None=None)->object:
    '一条带尾巴的对话气泡。颜色跟 currentColor，供卡片当图标'
    属性={'width':str(尺寸),'height':str(尺寸),'viewBox':'0 0 36 36',
        'fill':'none','aria-hidden':'true'}
    if 类名:
        属性['class']=类名
    return svg(属性,
        path({'d':'M12.1 15.1H22.5','stroke':'currentColor','stroke-width':'2'}),
        path({'d':'M12.1 19H17.3','stroke':'currentColor','stroke-width':'2'}),
        path({'d':'M7.6 22.9C6.2 20.6 5.7 17.8 6.3 15.2C6.8 12.5 8.2 10.1 10.4 8.4'
            'C12.5 6.8 15.2 5.9 17.9 6.1C20.6 6.2 23.2 7.3 25.1 9.2C27.1 11.1 28.3 13.6 28.5 16.3'
            'C28.8 19 28 21.7 26.4 23.9C24.8 26.1 22.5 27.7 19.8 28.3C17.6 28.8 15.3 28.6 13.2 27.8'
            'C12.4 27.5 11.7 26.8 10.8 26.6C9.8 26.5 8.6 26.9 7 28.3',
            'stroke':'currentColor','stroke-width':'2'}),
    )


class 侧边对话引导入口(组件):
    '卡片本体：图标、标题、说明与快捷键。点击时把这张签换成新会话'
    __样式表__=所有样式
    必需份额=('会话标识','页签','控制器','快捷键')

    def 读快捷(自身)->tuple:
        '新建侧边对话那一条快捷键的键帽与无障碍串'
        for 行 in 自身.属性['快捷键'].读目录():
            if isinstance(行,dict) and 行.get('id')==快捷标识:
                return tuple(行.get('keys') or ()),行.get('aria')
        return (),None

    def 选中(自身,页签标识:object)->可调用:
        '替换掉这张向导签，新开一场侧边对话'
        def 点(_事件:object=None):
            自身.属性['控制器'].创建(自身.属性['会话标识'],{'replaceTab':页签标识})
        return 点

    def 渲染(自身)->object:
        '整张卡片就是一颗按钮。快捷键只在登记过时画出键帽'
        页签=自身.属性['页签'].读()['tab']
        键,无障碍=自身.读快捷()
        子=[
            span({'class':'guideIcon','aria-hidden':'true'},对话气泡字形(26)),
            span({'class':'guideText','data-dsh-css':样式模块},
                span({'class':'guideTitle','data-dsh-css':样式模块},text('侧边对话')),
                span({'class':'guideDescription','data-dsh-css':样式模块},
                    text('从当前对话分一支出去，单独提问不影响主线'))),
        ]
        if len(键)>0:
            子.append(快捷键组(键))
        属性={
            'type':'button','class':'guideEntry','data-dsh-css':样式模块,
            'data-sidebar-right-guide-entry':'sidechat',
            '被点击时':自身.选中(页签['id']),
        }
        if 无障碍!=None:
            属性['aria-keyshortcuts']=无障碍
        return button(属性,*子)
