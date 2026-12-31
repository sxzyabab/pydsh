'面板操作的提示。标签页卸掉之后仍留在壳的覆盖层上'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ....客户端.ui_基础界面组件 import 吐司
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..会话与工作树.来源 import 提示变了

__all__=['操作提示']

撤销停留毫秒=6000


def 提示句(键:str,参数:dict|None=None)->str:
    '提示条上的中文'
    #键对上就返回中文，对不上原样返回键
    参数=参数 or {}
    if 键=='toast.removed':
        return '已从本会话移除 '+str(参数.get('name') or '')
    if 键=='toast.undo':
        return '撤销'
    if 键=='toast.undoFailed':
        return '撤销失败'
    if 键=='toast.removeFailed':
        return '移除失败'
    if 键=='toast.refreshFailed':
        return '刷新失败'
    if 键=='toast.copied':
        return '已复制链接'
    if 键=='toast.copyFailed':
        return '复制失败'
    if 键=='toast.branchesFailed':
        return '无法读取分支'
    if 键=='toast.worktreeFailed':
        return '无法更改工作树选项'
    if 键=='toast.worktreeStarted':
        return '会话已开始，无法再改用工作树'
    if 键=='toast.restored':
        return '工作树已恢复'
    if 键=='toast.restoreFailed':
        return '无法恢复工作树：'+str(参数.get('message') or '')
    if 键=='toast.leaveFailed':
        return '无法切换到项目目录，请稍后重试'
    if 键=='toast.markedReady':
        return '已将 '+str(参数.get('name') or '')+' 标记为可评审'
    if 键=='toast.markReadyFailed':
        return '标记失败：'+str(参数.get('message') or '')
    if 键=='toast.merged':
        return '已合并 '+str(参数.get('name') or '')
    if 键=='toast.mergeFailed':
        return '合并失败：'+str(参数.get('message') or '')
    if 键=='toast.mergeStale':
        return str(参数.get('name') or '')+' 有新的提交，确认后再合并'
    if 键=='toast.pathCopied':
        return '已复制路径'
    if 键=='toast.expandFailed':
        return '无法显示未变更的行：'+str(参数.get('message') or '')
    if 键=='toast.expandStale':
        return '文件在读取变更后又有修改，刷新后再展开'
    if 键=='toast.prompted':
        return '已发送：'+str(参数.get('text') or '')
    if 键=='toast.promptFailed':
        return '无法发送消息'
    if 键=='review.saveFailed':
        return '无法保存评审草稿，请检查浏览器存储后重试'
    if 键=='review.published':
        return '已发布到 '+str(参数.get('forge') or '')
    if 键=='review.submitted':
        return '已提交评审'
    if 键=='review.failed':
        return '提交失败：'+str(参数.get('message') or '')
    return 键


class 操作提示(组件):
    '成功可以撤销，失败带警告。序号没变就不换条'
    必需份额=('提示',)
    __监听事件__=(提示变了,)

    def 取提示(自身)->dict|None:
        '这一轮的提示，没有就是 None'
        提示=自身.属性['提示'].读快照()
        return 提示 if isinstance(提示,dict) else None

    def 渲染(自身)->object:
        '一条吐司挂在浮层槽上；没有提示时这一层仍是空壳'
        子=[]
        坑=自身.取坑(自身.吐司标识())
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)

    def 吐司标识(自身)->str:
        '吐司子组件的标识。序号变了就换一条，旧的自然拆掉'
        提示=自身.取提示()
        return '提示' if 提示 is None else '提示'+str(提示.get('seq'))

    def 子组件(自身)->tuple:
        '序号变了就换一条吐司'
        提示=自身.取提示()
        if 提示 is None:
            return ()
        份额={'text':提示句(提示['key'],提示.get('params')),'onDone':自身.属性['提示'].关闭}
        if 提示.get('tone')=='success':
            份额['tone']='success'
        if callable(提示.get('undo')):
            份额['holdMs']=撤销停留毫秒

            def 点击_撤销按钮(事件:object|None=None):
                '先关掉提示再撤销'
                关掉=自身.属性['提示'].关闭
                if callable(关掉):
                    关掉()
                撤销=提示.get('undo')
                if callable(撤销):
                    撤销()

            份额['actions']=[{'label':'撤销','onClick':点击_撤销按钮}]
        return ((自身.吐司标识(),吐司,份额),)
