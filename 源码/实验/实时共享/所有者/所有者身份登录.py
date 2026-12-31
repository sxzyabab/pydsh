'对话框里的所有者身份，以及这一页上的一次中继登录'
from __future__ import annotations
lazy import threading
lazy from datetime import datetime
lazy from ..所有者身份 import 获取身份主体标签
lazy from ..分享选项 import 分享选项工具
lazy from ..所有者分享 import 所有者分享工具
lazy from .所有者身份 import 读所有者身份,未知所有者身份
lazy from .所有者登录 import (
    开始所有者登录,宿主所有者登录,登录已取消,登录已过期,登录不符,
    登录重放,登录不可用,登录被拦,
)
__all__=['所有者身份登录']


def 本地时间(文本:str)->str:
    '身份行上的到期时间。解析不了就原样'
    try:
        时刻=datetime.fromisoformat(文本.replace('Z','+00:00'))
    except ValueError:
        return 文本
    return 时刻.astimezone().strftime('%Y-%m-%d %H:%M:%S')


class 所有者身份登录:
    '只陈述宿主报过的身份。读不懂就是 unknown'
    def __init__(自身,选项:object):
        '记下分享远程、生效地址和登录完成回调'
        自身.选项=选项 if isinstance(选项,dict) else {}
        自身.宿主窗口=自身.选项.get('window')
        自身.分享=自身.选项.get('shares')
        自身.中继=自身.选项.get('relay')
        自身.译函数=自身.选项.get('t')
        自身.验证回调=自身.选项.get('onVerified')
        自身.变更=自身.选项.get('变更')
        自身.状态=dict(未知所有者身份)
        自身.登录=None
        自身.代数=0
        自身.尝试=None
        自身.已停=False
        自身.卸监听=[]

    def 通知(自身):
        '状态变了就告诉对话框'
        if callable(自身.变更):
            自身.变更()

    def 停止(自身):
        '关掉对话框就取消这一次登录'
        自身.已停=True
        if 自身.尝试 is not None and callable(自身.尝试.get('cancel')):
            自身.尝试['cancel']()
        for 卸下 in 自身.卸监听:
            卸下()
        自身.卸监听=[]

    def 忙碌(自身)->bool:
        '还在飞、而且既没失败也没完成'
        if 自身.登录 is None:
            return False
        阶段=自身.登录.get('phase')
        return 阶段!='failed' and 阶段!='verified'

    def 需要验证(自身)->bool:
        '过期、未登录、或地址已经换过'
        状态=自身.状态.get('state')
        return 状态 in ('expired','unverified','relay-changed')

    def 装载(自身):
        '按生效地址重读。地址变了先收成 unknown，免得沿用上一台的已登录'
        中继=自身.中继
        if 中继 is None:
            return
        自身.代数=自身.代数+1
        当前代=自身.代数
        if 自身.状态.get('relay')!=中继:
            自身.状态={'state':'unknown','relay':中继}
            自身.通知()

        def 读取身份():
            '不挡住对话框'
            try:
                结果=所有者分享工具.调用分享(自身.分享,'identity',{'relay':中继})
                成功,数据,_=所有者分享工具.读远程(结果)
                读到=读所有者身份(数据 if 成功 else None,中继)
            except Exception:
                读到={'state':'unknown','relay':中继}
            if 自身.已停 or 当前代!=自身.代数:
                return
            自身.状态=读到
            自身.通知()

        线程=threading.Thread(target=读取身份)
        线程.daemon=True
        线程.start()

    def 刷新(自身):
        '再读一次当前地址'
        自身.装载()

    def 报告(自身,阶段:str,失败:object=None):
        '登录阶段变了就改行。完成后再读宿主的回答'
        if 自身.已停:
            return
        登录项={'phase':阶段}
        if 失败 is not None:
            登录项['failure']=失败
        自身.登录=登录项
        if 阶段=='verified':
            if callable(自身.验证回调):
                自身.验证回调()
            自身.刷新()
        自身.通知()

    def 开始(自身):
        '在生效地址上开始这一次登录'
        if 自身.中继 is None or 自身.中继=='':
            return
        if 自身.尝试 is not None and callable(自身.尝试.get('cancel')):
            自身.尝试['cancel']()
        自身.登录={'phase':'opening'}
        自身.通知()
        自身.尝试=开始所有者登录({
            'host':宿主所有者登录(自身.宿主窗口,自身.中继),
            'page':自身.宿主窗口,
            'report':自身.报告,
        })

    def 换地址(自身,中继:str|None):
        '地址变了就按新地址重读'
        自身.中继=中继
        自身.装载()

    def 名称(自身)->str:
        '有显示名用显示名，否则用主体末段'
        if 自身.状态.get('displayName') is not None:
            return 自身.状态['displayName']
        主体=自身.状态.get('subjectId')
        if 主体 is None:
            return ''
        return 获取身份主体标签(主体)

    def 状态行(自身)->str:
        '还没 verified 时，这一行说明差什么'
        状态=自身.状态.get('state')
        if 状态=='expired':
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.expired')
        if 状态=='relay-changed':
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.relayChanged')
        if 状态=='relay-unsupported':
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.relayUnsupported')
        if 状态=='unverified':
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.unverified')
        return 分享选项工具.获取文案(自身.译函数,'dialog.identity.unknown')

    def 提示(自身)->str|None:
        '已登录时，到期时间放在提示里'
        if 自身.状态.get('state')!='verified' or 自身.状态.get('expiresAt') is None:
            return None
        到期=分享选项工具.获取文案(自身.译函数,'dialog.identity.expires',{'time':本地时间(自身.状态['expiresAt'])})
        if 自身.状态.get('renewed') is True:
            return 到期+' · '+分享选项工具.获取文案(自身.译函数,'dialog.identity.renewed')
        return 到期

    def 阶段行(自身,阶段:str,失败:object)->str:
        '进行中的阶段，以及失败原因'
        if 阶段=='opening':
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginOpening')
        if 阶段=='waiting':
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginWaiting')
        if 阶段=='verifying':
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginVerifying')
        if isinstance(失败,登录已取消):
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginCancelled')
        if isinstance(失败,登录已过期):
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginExpired')
        if isinstance(失败,登录不符):
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginMismatch')
        if isinstance(失败,登录重放):
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginReplayed')
        if isinstance(失败,登录不可用):
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginUnavailable')
        if isinstance(失败,登录被拦):
            return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginBlocked')
        return 分享选项工具.获取文案(自身.译函数,'dialog.identity.loginFailed')

    def 启动(自身):
        '回到这一页时重读身份'
        窗口=自身.宿主窗口

        def 焦点(事件:object):
            '页面重新得到焦点就重读'
            事件=None
            文档=窗口.document
            if getattr(文档,'hidden',False):
                return
            自身.刷新()

        窗口.addEventListener('focus',焦点)
        窗口.document.addEventListener('visibilitychange',焦点)

        def 卸焦点():
            '卸下焦点和可见性'
            窗口.removeEventListener('focus',焦点)
            窗口.document.removeEventListener('visibilitychange',焦点)

        自身.卸监听.append(卸焦点)
        自身.装载()
