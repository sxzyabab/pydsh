'''用户动作与事件处理。混入 目录浏览器。

动作只改本地状态并请求刷新；描述由组件本体每轮重造。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .目录列举 import 目录条目,失败工具

__all__=['目录交互']


################################ 动作 ################################

class 目录交互:
    '新建、采纳、关闭与卡片内事件。混入 目录浏览器'

    def 确认创建(自身,事件:object=None):
        '在目标下建出这个文件夹，并选中它'
        目标=自身.目标路径()
        if 目标 is None or 自身.文件夹草稿 is None or 自身.创建中:
            return
        名=自身.文件夹草稿
        if 名.strip()=='':
            return
        自身.创建中=True
        自身.创建错误=None
        世代=自身.打开世代
        try:
            新路径=自身.规格.创建目录(目标,名)
        except Exception as 原因:
            if 世代!=自身.打开世代:
                return
            自身.创建中=False
            自身.创建错误=失败工具.失败说明(原因)
            自身.刷新()
            return
        if 世代!=自身.打开世代:
            return
        自身.创建中=False
        自身.文件夹草稿=None
        发出=自身.启动列举(目标)
        自身.加载中=True
        自身.错误=None
        if 发出.错误 is not None:
            if 发出.序号==自身.请求序号:
                自身.加载中=False
                自身.慢扫描=False
                自身.错误=发出.错误
            自身.刷新()
            return
        if 发出.序号!=自身.请求序号:
            自身.刷新()
            return
        自身.左层=发出.列举
        自身.加载中=False
        自身.慢扫描=False
        自身.选定(目录条目(名称=名,路径=新路径,隐藏=False))
        自身.刷新()

    def 请求关闭(自身):
        '遮罩或 Escape。新建框开着，或主人正在采纳时，不关'
        if 自身.文件夹草稿 is not None or 自身.规格.忙碌:
            return
        自身.规格.取消()

    def 请求关创建(自身):
        '新建框的遮罩或 Escape。正在创建时不关'
        if 自身.创建中:
            return
        自身.文件夹草稿=None
        自身.刷新()


    ################################ 卡片内事件 ################################

    def 点击_遮罩(自身,事件:object=None):
        '点主遮罩等于取消'
        自身.请求关闭()

    def 点击_创建遮罩(自身,事件:object=None):
        '点新建框的遮罩等于关掉新建框'
        自身.请求关创建()

    def 范围按键(自身,事件:object):
        '编辑路径时 Escape 只收起编辑，不关对话框'
        if 事件.key!='Escape' or 自身.路径草稿 is None:
            return
        事件.stopPropagation()
        自身.取消路径编辑()
        自身.刷新()

    def 点击_路径层(自身,路径:str)->可调用:
        '跳到这一层的回调'
        def 被点击(事件:object=None):
            '提交这一层'
            自身.导航(路径)
            自身.刷新()
        return 被点击

    def 点击_路径编辑(自身,事件:object=None):
        '打开路径编辑。没有列出的层就从空草稿开始'
        自身.取代()
        自身.加载中=False
        自身.慢扫描=False
        自身.预览挂起=False
        if 自身.左层 is None:
            自身.路径草稿=''
            自身.刷新()
            return
        if 自身.选中 is not None:
            基=自身.选中.路径
        else:
            基=自身.左层.路径
        分隔=自身.左层.分隔符
        if not 基.endswith(分隔):
            基=基+分隔
        自身.路径草稿=基
        自身.刷新()

    def 改路径(自身,事件:object):
        '从输入框读回路径，并作废旧的导航'
        自身.取代()
        自身.加载中=False
        自身.慢扫描=False
        自身.预览挂起=False
        自身.路径草稿=事件.target.value
        自身.刷新()

    def 路径键(自身,事件:object):
        'Enter 提交当前草稿。Escape 由卡片处理'
        if 事件.key!='Enter':
            return
        #输入法的确认键不算提交：Safari 的确认键落在组合结束之后，要看 keyCode
        if 事件.isComposing==True or 事件.keyCode==229:
            return
        事件.preventDefault()
        if 自身.路径草稿 is None or 自身.路径草稿.strip()=='':
            return
        自身.预览挂起=True
        自身.导航(自身.路径草稿)
        自身.刷新()

    def 点击_行(自身,条目:目录条目,选中回调:可调用)->可调用:
        '这一行被点击，交给列的主人'
        def 被点击(事件:object=None):
            '选中这一行'
            选中回调(条目)
        return 被点击

    def 留焦点(自身,事件:object):
        '路径编辑中按下别把焦点带走'
        事件.preventDefault()

    def 点击_条目(自身,条目:目录条目):
        '左列选中后刷新'
        自身.选定(条目)
        自身.刷新()

    def 点击_目录(自身,条目:目录条目):
        '右列进入一层后刷新'
        if 自身.右层 is None:
            return
        自身.左层=自身.右层
        自身.点击_条目(条目)

    def 点击_新建文件夹按钮(自身,事件:object=None):
        '打开新建文件夹'
        自身.文件夹草稿=''
        自身.创建错误=None
        自身.刷新()

    def 点击_隐藏开关(自身,事件:object=None):
        '切换隐藏文件'
        自身.显示隐藏=not 自身.显示隐藏
        自身.刷新()

    def 点击_取消按钮(自身,事件:object=None):
        '不选目录'
        自身.规格.取消()

    def 点击_打开按钮(自身,事件:object=None):
        '采纳选中，否则采纳当前层'
        路径=自身.目标路径()
        if 路径 is not None:
            自身.规格.采纳(路径)

    def 点击_取消创建按钮(自身,事件:object=None):
        '不新建'
        自身.文件夹草稿=None
        自身.刷新()

    def 改文件夹名(自身,事件:object):
        '从输入框读回文件夹名，整张卡跟着刷新'
        自身.文件夹草稿=事件.target.value
        自身.刷新()

    def 文件夹键(自身,事件:object):
        'Enter 创建，Escape 关掉新建框'
        if 事件.key=='Escape':
            事件.stopPropagation()
            if 自身.创建中 is not True:
                自身.文件夹草稿=None
                自身.刷新()
            return
        if 事件.key!='Enter':
            return
        if 事件.isComposing==True or 事件.keyCode==229:
            return
        事件.preventDefault()
        自身.确认创建()
