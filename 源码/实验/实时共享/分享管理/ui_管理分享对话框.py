'列出这一宿主的全部分享。点一行打开那个会话的分享对话框'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,li,p,span,strong,ul
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from ....客户端.ui_基础界面组件 import 模态,风险确认
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..分享选项 import 分享选项工具
lazy from ..所有者分享 import 所有者分享工具
lazy from .分享编辑状态 import 后台列出分享
lazy from .ui_分享对话框 import 错误行
lazy from .样式_分享对话框 import 样式模块,所有样式
__all__=['管理分享对话框']


class 管理分享对话框(组件):
    '列表、打开、以及停掉之前的确认'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存份额和本地状态，不建节点'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.列表=[]
        自身.已装=False
        自身.错误=''
        自身.停止目标=None
        自身.已确认=False
        自身.正在停=False
        自身.已启=False
        自身.已停=False
        自身.已关=False

    def 渲染(自身)->object:
        '两个对话框由渲染器安放，这一层不占布局'
        自身.启动()
        子=[]
        for 标识 in ('模态','确认'):
            坑=自身.取坑(标识)
            if 坑 is not None:
                子.append(坑)
        return span({'style':'display:contents'},*子)

    def 子组件(自身)->tuple:
        '列表模态常在，停掉之前再叠一层确认'
        if 自身.已关:
            return ()
        译函数=自身.属性.get('t')
        项=[('模态',模态,自身.模态份额(译函数))]
        if 自身.停止目标 is not None:
            项.append(('确认',风险确认,自身.确认份额(译函数)))
        return tuple(项)

    def 启动(自身):
        '打开时列一次'
        if 自身.已启 or 自身.已关:
            return
        自身.已启=True

        def 取分享()->object:
            '这一轮的分享远程'
            return 自身.属性.get('shares')

        def 已停()->bool:
            '关掉之后迟到的回答不再发布'
            return 自身.已停 is True

        def 收下(列表:list):
            '列成功就换掉管理器里的列表'
            自身.列表=列表
            自身.已装=True

        def 失败():
            '列失败就说明管理器不可用'
            自身.错误=分享选项工具.获取文案(自身.属性.get('t'),'manage.unavailable')

        后台列出分享(取分享,已停,收下,失败,自身.通知)

    def 通知(自身):
        '列表或确认变了就刷新'
        if 自身.已关 or 自身.根 is None:
            return
        自身.刷新()

    def 拆除(自身):
        '停掉后台列举'
        自身.已关=True
        自身.已停=True
        super().拆除()

    def 关闭(自身):
        '关掉管理器'
        关闭回调=自身.属性.get('onClose')
        自身.拆除()
        if callable(关闭回调):
            关闭回调()

    def 停止分享(自身):
        '确认之后停掉选中的那一份'
        目标=自身.停止目标
        if 目标 is None:
            return
        自身.正在停=True
        自身.错误=''
        自身.刷新()
        try:
            结果=所有者分享工具.调用分享(自身.属性.get('shares'),'stop',{'shareId':所有者分享工具.字段(目标,'shareId')})
            成功,_,_=所有者分享工具.读远程(结果)
            if 成功 is not True:
                自身.错误=分享选项工具.获取文案(自身.属性.get('t'),'dialog.stopFailed')
            else:
                留下=[]
                标识=所有者分享工具.字段(目标,'shareId')
                for 一项 in 自身.列表:
                    if 所有者分享工具.字段(一项,'shareId')!=标识:
                        留下.append(一项)
                自身.列表=留下
                自身.停止目标=None
                自身.已确认=False
        except Exception:
            自身.错误=分享选项工具.获取文案(自身.属性.get('t'),'dialog.stopFailed')
        finally:
            自身.正在停=False
            自身.刷新()

    def 模态份额(自身,译函数:object)->dict:
        '列表、说明与完成钮'
        子节点=[p({
            'class':'description','data-dsh-css':样式模块,
        },分享选项工具.获取文案(译函数,'manage.description'))]
        if 自身.已装 is not True and 自身.错误=='':
            子节点.append(p({
                'class':'noRequests','data-dsh-css':样式模块,
            },分享选项工具.获取文案(译函数,'manage.loading')))
        if 自身.已装 and len(自身.列表)==0:
            子节点.append(p({
                'class':'noRequests','data-dsh-css':样式模块,
            },分享选项工具.获取文案(译函数,'manage.empty')))
        if len(自身.列表)>0:
            子节点.append(ul({
                'class':'outgoingList','data-dsh-css':样式模块,
            },*[自身.造列表项(分享,译函数) for 分享 in 自身.列表]))
        if 自身.错误!='':
            子节点.append(错误行(自身.错误))
        表单=div({'class':'form','data-dsh-css':样式模块},*子节点)
        完成=按钮(变体='primary',按下=自身.关闭,子节点=分享选项工具.获取文案(译函数,'manage.done'))
        return {
            'open':True,'onClose':自身.关闭,
            'title':分享选项工具.获取文案(译函数,'manage.title'),
            'closeLabel':分享选项工具.获取文案(译函数,'manage.done'),
            'class':'modal','children':表单,'footer':完成,
        }

    def 造列表项(自身,分享:object,译函数:object)->object:
        '一行分享：标题、在线态与两个动作'
        标题=所有者分享工具.字段(分享,'sessionTitle') or ''
        在线=所有者分享工具.字段(分享,'online') is True
        打开=自身.属性.get('onOpenShare')
        return li({'class':'outgoingItem','data-dsh-css':样式模块},
            div({'class':'managerRow','data-dsh-css':样式模块},
                strong({'title':标题},标题),
                span({
                    'class':'online' if 在线 else 'offline',
                    'data-dsh-css':样式模块,
                },分享选项工具.获取文案(译函数,'dialog.share.online' if 在线 else 'dialog.share.offline')),
                div({'class':'managerActions','data-dsh-css':样式模块},
                    按钮(
                        变体='outline',尺寸='sm',
                        禁用=not callable(打开),
                        按下=自身.打开这一份(分享),
                        子节点=分享选项工具.获取文案(译函数,'manage.open')),
                    按钮(
                        变体='ghost',尺寸='sm',
                        按下=自身.准备停止(分享),
                        子节点=分享选项工具.获取文案(译函数,'manage.cancelShare')),
                ),
            ),
        )

    def 确认份额(自身,译函数:object)->dict:
        '停掉之前的风险确认'
        return {
            'open':True,
            'title':分享选项工具.获取文案(译函数,'manage.stop.title'),
            'description':分享选项工具.获取文案(译函数,'manage.stop.description'),
            'acknowledgeLabel':分享选项工具.获取文案(译函数,'manage.stop.acknowledge'),
            'cancelLabel':分享选项工具.获取文案(译函数,'dialog.cancel'),
            'closeLabel':分享选项工具.获取文案(译函数,'manage.done'),
            'confirmLabel':分享选项工具.获取文案(译函数,'dialog.stop'),
            'acknowledged':自身.已确认,'disabled':自身.正在停,
            'onAcknowledgedChange':自身.改确认,
            'onCancel':自身.取消确认,'onConfirm':自身.停止分享,
        }

    def 取消确认(自身):
        '关掉确认，不停止分享'
        自身.已确认=False
        自身.停止目标=None
        自身.刷新()

    def 改确认(自身,确认:object):
        '勾上才能按停止'
        自身.已确认=确认 is True
        自身.刷新()

    def 打开这一份(自身,分享:object)->可调用:
        '交给外面切会话并打开分享对话框'
        def 打开本份():
            '带上会话标识和标题'
            打开=自身.属性.get('onOpenShare')
            if callable(打开):
                打开(所有者分享工具.字段(分享,'sessionId'),所有者分享工具.字段(分享,'sessionTitle') or '')
        return 打开本份

    def 准备停止(自身,分享:object)->可调用:
        '先弹出确认'
        def 请求停止():
            '选中这一份，勾选清掉'
            自身.停止目标=分享
            自身.已确认=False
            自身.刷新()
        return 请求停止
