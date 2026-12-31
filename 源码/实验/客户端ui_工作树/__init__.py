'''让会话在 Git 工作树中开始。

客户端在新会话那一行增加「新建工作树」选项，在输入框上方增加创建卡片，
并在插件页增加工作树设置。宿主端的 worktreeUi 远程服务把每个被跟随会话的
工作树状态推给客户端，并把用户的选择转给工作树服务。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from ...依赖.cordis import 服务
lazy from .类型 import 工作树界面状态, 工作树界面错误, 工作树基线, 命名规则
lazy from .观察 import 会话观察, 观察表
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '工作树界面插件','工作树界面服务','工作树界面状态','工作树界面错误',
    '工作树基线','命名规则','观察表',
]

错误码表=(
    'worktreeUi/session-started','worktreeUi/invalid-branch','worktreeUi/invalid-name',
    'worktreeUi/branch-exists','worktreeUi/not-a-checkout','worktreeUi/no-worktree',
    'worktreeUi/session-busy','worktreeUi/not-waiting','worktreeUi/restore-failed',
)


class 工作树界面服务(服务):
    '''worktreeUi 远程服务。

    自身不保存工作树状态；每个方法都转给 ctx.worktrees。'''
    依赖=['worktrees']

    def __init__(自身,上下文:上下文):
        '登记服务与观察表'
        super().__init__(上下文,'worktreeUi')
        自身._观察=观察表()
        自身._锁=threading.Lock()

    def 跟随(自身,会话:object)->工作树界面状态:
        '读一个会话的工作树状态'
        return 自身._观察.状态(自身.ctx,会话)

    def 重看(自身,会话:object)->工作树界面状态:
        '重新检查被跟随会话的检出'
        return 自身._观察.重新检查(自身.ctx,会话)

    def 请求工作树(自身,会话:object,基线:str,名称:str|None=None)->工作树界面状态:
        '记录或替换一个工作树请求'
        if not isinstance(基线,str) or 基线=='':
            raise 工作树界面错误('worktreeUi/invalid-branch','基线分支不能为空')
        if 名称 is not None:
            命名规则.校验(名称)
        自身.ctx.worktrees.请求(会话,基线,名称)
        return 自身.重看(会话)

    def 撤回请求(自身,会话:object)->工作树界面状态:
        '撤回请求，让等待中的消息在当前检出里继续'
        自身.ctx.worktrees.撤回(会话)
        return 自身.重看(会话)

    def 停止创建(自身,会话:object)->工作树界面状态:
        '停止消息正在等待的创建'
        自身.ctx.worktrees.停止创建(会话)
        return 自身.重看(会话)

    def 重试(自身,会话:object,获取:bool=True)->工作树界面状态:
        '为等待中的消息再做一次尝试'
        自身.ctx.worktrees.重试(会话,获取)
        return 自身.重看(会话)

    def 恢复(自身,会话:object)->工作树界面状态:
        '重新检出已删除的工作树'
        自身.ctx.worktrees.恢复(会话)
        return 自身.重看(会话)

    def 在项目中继续(自身,会话:object)->工作树界面状态:
        '把会话移回源检出目录'
        自身.ctx.worktrees.移回项目(会话)
        return 自身.重看(会话)

    def 基线表(自身,会话:object,查询:str='')->tuple:
        '按工作树服务的结果列出基线分支'
        return tuple(自身.ctx.worktrees.基线分支(会话,查询))


class 工作树界面插件:
    '登记 worktreeUi 服务与界面槽位条目'
    依赖=['worktrees']
    可选依赖=['slots']#缺了就没有界面条目

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '登记服务；有槽位时挂界面条目'
        服务实例=工作树界面服务(自身.上下文)
        自身.上下文.worktreeUi=服务实例
        def 挂槽位(槽位上下文:上下文,*位置参数:object):
            槽位上下文.slots.登记({'name':'conversation.hero.options','order':15},{
                'kind':'worktree-ui.option','service':'worktreeUi',
            })
            槽位上下文.slots.登记({'name':'conversation.input.dock','order':5},{
                'kind':'worktree-ui.progress','service':'worktreeUi',
            })
            槽位上下文.slots.登记({'name':'shell.overlay'},{
                'kind':'worktree-ui.toast','service':'worktreeUi',
            })
            槽位上下文.slots.登记({'name':'sidebar.session.row.hover','order':15},{
                'kind':'worktree-ui.row','service':'worktreeUi',
            })
            槽位上下文.slots.登记({'name':'plugins.row.config'},{
                'kind':'worktree-ui.settings','service':'worktreeUi',
            })
        自身.上下文.依赖启动(['slots'],挂槽位)


default=工作树界面插件
