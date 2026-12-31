'单条文件引用自己画出引用方框，打开失败时在原处画一份提示对话框'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,span
lazy from ..ui_基础界面组件 import 模态规格
lazy from ..ui_基础界面组件 import 引用方框
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 模态样式模块
lazy from ..ui_基础界面组件 import 组件

__all__=['文件引用','文件夹引用']


class 失败对话框(div):
    '''打开失败的提示。遮罩固定定位，留在这一条引用方框的描述里即可整页盖住。'''
    def __init__(自身,路径:object,关闭:可调用,重试:可调用):
        规格=模态规格(
            打开=True,
            无头=False,
            标题='无法打开文件',
            关闭文案='关闭',
            说明='无法打开“'+str(路径)+'”，请重试或关闭此提示',
            正文=None,
            页脚=[
                按钮('关闭',变体='outline',按下=关闭),
                按钮('重试',变体='primary',按下=重试),
            ],
            关闭=关闭,
            类名='',
            内容类='',
        )
        super().__init__({'class':'root','data-dsh-css':模态样式模块},
            *规格.拼对话框(关闭))


class 文件引用(组件):
    '文件引用方框。能点时按会话打开，失败只留在这一条上'
    必需份额=('node','openFile')

    def __init__(自身,属性:object=None,**关键字参数:object):
        '只记失败路径，引用方框身份由这一轮的内容决定'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.失败路径=None

    def 数据(自身)->dict:
        '文本节点里的路径和标签'
        return 自身.属性['node']['data']

    def 面(自身)->dict:
        '引用方框份量。可点时接上打开'
        数据=自身.数据()
        原文=自身.属性.get('raw')
        可交互=bool(自身.属性.get('interactive'))
        材料={
            'appearance':'file',
            'label':数据['label'],
            'title':'' if 原文 is None else str(原文),
        }
        if 可交互:
            材料['onActivate']=自身.打开
        return 材料

    def 子组件(自身)->tuple:
        '一只引用方框。标签、标题或可点性变了就换一只新的'
        材料=自身.面()
        标识='引用:'+str(材料['label'])+':'+材料['title']+':'+str('onActivate' in 材料)
        return ((标识,引用方框,材料),)

    def 渲染(自身)->object:
        '引用方框坑，打开失败时接一份提示对话框'
        材料=自身.面()
        标识='引用:'+str(材料['label'])+':'+材料['title']+':'+str('onActivate' in 材料)
        坑=自身.取坑(标识)
        子=[]
        if 坑 is not None:
            子.append(坑)
        if 自身.失败路径 is not None:
            子.append(失败对话框(
                自身.失败路径,自身.关闭,自身.打开))
        return span({},*子,样式={'display':'contents'})

    def 打开(自身,事件:object=None):
        '按来源会话打开。失败只留下这一条的提示'
        路径=自身.数据()['path']
        try:
            自身.属性['openFile'](路径)
        except Exception:
            自身.失败路径=路径
            自身.刷新()
            return
        自身.失败路径=None
        自身.刷新()

    def 关闭(自身,事件:object=None):
        '关掉这一条的失败提示，引用方框还在'
        自身.失败路径=None
        自身.刷新()


class 文件夹引用(组件):
    '目录只显示标签，即使周围的文字允许打开文件'
    必需份额=('node',)

    def 面(自身)->dict:
        '目录引用方框的外观和文字'
        数据=自身.属性['node']['data']
        原文=自身.属性.get('raw')
        return {
            'appearance':'folder',
            'label':数据['label'],
            'title':'' if 原文 is None else str(原文),
        }

    def 子组件(自身)->tuple:
        '一只目录引用方框。标签或标题变了就换一只新的'
        材料=自身.面()
        标识='引用:'+str(材料['label'])+':'+材料['title']
        return ((标识,引用方框,材料),)

    def 渲染(自身)->object:
        '引用方框坑，外层不占布局'
        材料=自身.面()
        标识='引用:'+str(材料['label'])+':'+材料['title']
        坑=自身.取坑(标识)
        if 坑 is None:
            return span({},样式={'display':'contents'})
        return span({},坑,样式={'display':'contents'})
