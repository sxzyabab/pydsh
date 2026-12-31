'语音激活和识别不可用时共用的模态'
from __future__ import annotations
lazy from pywebbridge.元素 import p,span#说明段与不占布局的壳
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...客户端.ui_基础界面组件 import 按钮,按钮所有样式
lazy from ...客户端.ui_基础界面组件 import 模态
lazy from .样式_语音输入 import 所有样式 as 语音输入所有样式

__all__=['语音输入安装对话框']

所有样式=(*语音输入所有样式,*按钮所有样式)#底部两颗按钮要原语样式


class 语音输入安装对话框(组件):
    '把激活或麦克风点击导向已有的插件详情。从不启动准备或录音'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '对话框由渲染器安放，这一层不占布局'
        子=[]
        坑=自身.取坑('模态')
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)

    def 子组件(自身)->tuple:
        '需要安装时用安装文案，否则说明尚未就绪'
        要安装=自身.属性.get('needsInstallation') is True
        if 要安装:#首次安装
            标题='使用语音输入前需要安装'
            正文=('语音输入插件已开启。首次使用需要在本机下载并准备识别模型，'
                '请前往插件详情页查看空间、内存和时间说明，再开始安装。')
            前往文='前往安装'
        else:#识别还不可用
            标题='语音识别尚未就绪'
            正文=('请前往语音插件详情页查看识别服务状态、准备进度或错误信息')
            前往文='前往语音插件设置'
        稍后=按钮(
            子节点='稍后',
            变体='ghost',
            按下=自身.属性.get('onDismiss'),
        )
        前往=按钮(
            子节点=前往文,
            变体='primary',
            按下=自身.属性.get('onOpenDetails'),
            额外属性={'data-modal-autofocus':True},
        )
        return (('模态',模态,{
            'open':自身.属性.get('open') is True,
            'title':标题,
            'closeLabel':'取消',
            'onClose':自身.属性.get('onDismiss'),
            'children':p({},正文),
            'footer':[稍后,前往],
        }),)
