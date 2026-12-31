'浮层提示：把当前那一条提示变成共享吐司。归档提示还带撤销与筛选两个动作'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import span
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 材料图标
lazy from ..ui_基础界面组件 import 组件
lazy from .存储 import 行提示变了,浏览状态变了
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['行动作提示']


class 行动作提示(组件):
    '浮层上的当前提示。没有提示就不画'
    __监听事件__=(行提示变了,浏览状态变了)
    必需份额=('行提示',)

    def 提示(自身)->dict|None:
        '当前提示。没有就是 None'
        return 自身.属性['行提示'].读快照()

    def 子组件(自身):
        '一条共享吐司。内容由提示种类映射而来'
        提示=自身.提示()
        if 提示 is None:
            return
        yield ('吐司',吐司,自身.展示(提示))

    def 渲染(自身)->元素:
        '吐司由渲染器安放在自己的坑里，这层包裹不占布局'
        子=[]
        坑=自身.取坑('吐司')
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)

    def 展示(自身,提示:dict)->dict:
        '把一条提示收成吐司的份额。认识的种类给对应文案，其余用默认失败'
        种类=提示.get('kind')
        动作=[]
        if 种类 in ('archived','stoppedAndArchived'):
            会话号=提示.get('sessionId')
            撤销归档=自身.属性['undoArchive']

            def 点击_撤销(_事件:JavaScript对象|None=None):
                '撤销'
                撤销归档(会话号)

            动作.append({'label':'撤销','onClick':点击_撤销})
            if 自身.属性['存储'].读快照().归档筛选=='default':
                显示已归档=自身.属性['showArchived']

                def 点击_筛选(_事件:JavaScript对象|None=None):
                    '筛选'
                    显示已归档()

                动作.append({'label':'筛选已归档会话','onClick':点击_筛选})
            文字='会话已归档' if 种类=='archived' else '已停止并归档'
            return {'text':文字,'tone':'success','holdMs':6000,'actions':动作}
        if 种类=='sessionIdCopied':
            文字,语气,保持='会话 ID 已复制','success',None
        elif 种类=='sessionIdCopyFailed':
            文字,语气,保持='复制失败，请重试','warning',None
        elif 种类=='pinFailed':
            文字,语气,保持='置顶失败，请稍后重试','warning',None
        elif 种类=='unpinFailed':
            文字,语气,保持='取消置顶失败，请稍后重试','warning',None
        elif 种类=='archivedNotOpenable':
            文字,语气,保持='已归档对话暂时无法查看，请取消归档后查看','warning',None
        elif 种类=='defaultWorkspaceFailed':
            文字,语气,保持='无法创建默认工作区，请通过“选择工作区”选择文件夹','warning',None
        elif 种类=='createFailed':
            说明=提示.get('message') or ''
            文字,语气,保持=f'新建会话失败：{说明}','warning',6000
        elif 种类=='shortcutForkFailed':
            if 提示.get('reason')=='unavailable':
                文字,语气,保持='当前会话没有已结束的轮次','plain',None
            else:
                文字,语气,保持='无法分叉会话，请重试','plain',None
        else:
            raise RuntimeError('未知的提示种类：'+str(种类))
        字段={'text':文字}
        if 语气=='success':
            字段['tone']='success'
        if 语气=='warning':
            字段['icon']=材料图标('warning',14)
        if 保持 is not None:
            字段['holdMs']=保持
        return 字段
