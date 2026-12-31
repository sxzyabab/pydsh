'已存分享的权限、分叉和端点。一次保存提交这三项'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import threading
lazy import time
lazy from ..分享选项 import 分享选项工具
lazy from ..所有者分享 import 所有者分享工具
lazy from .分享类型 import 分享类型工具
lazy from .ui_分享能力选择 import 层级选择,选择键,相同键,读已存层级
lazy from ..查看者能力 import 读会话模式
__all__=['分享编辑状态','后台列出分享']


def 后台列出分享(取分享:可调用,已停:可调用,收下:可调用,失败:可调用,完成:可调用):
    def 读取分享列表():
        '列失败就说明管理器不可用'
        try:
            结果=所有者分享工具.调用分享(取分享(),'list')
            if 已停():
                return
            成功,数据,_=所有者分享工具.读远程(结果)
            if 成功 is not True:
                if 已停() is not True:
                    失败()
            else:
                收下(list(所有者分享工具.字段(数据,'shares') or []))
        except Exception:
            if 已停() is not True:
                失败()
        if 已停() is not True:
            完成()

    线程=threading.Thread(target=读取分享列表)
    线程.daemon=True
    线程.start()


class 分享编辑状态:
    '已存记录、所有者还没存的选择，以及一次保存'
    def __init__(自身,选项:object):
        '记下分享远程和这一会话'
        自身.选项=选项 if isinstance(选项,dict) else {}
        自身.分享=自身.选项.get('shares')
        自身.会话标识=自身.选项.get('sessionId')
        自身.译函数=自身.选项.get('t')
        自身.采纳链接=自身.选项.get('onLink')
        自身.变更=自身.选项.get('变更')
        自身.访问=None
        自身.提供=[]
        自身.存下能力=[]
        自身.存下到期=None
        自身.已存权限={'fork':False}
        自身.挑选层级=None
        自身.挑选模式=None
        自身.挑选分叉=None
        自身.挑选到期=False
        自身.保存中=False
        自身.保存提示=''
        自身.保存错误=''
        自身.已警告丢弃=False
        自身.可编辑分享=None
        自身.权限分享=None
        自身.未保存=False
        自身.已停=False
        自身.能力控件标识='liveshare-edit-cap-'+str(id(自身))
        自身.模式控件标识='liveshare-edit-mode-'+str(id(自身))

    def 通知(自身):
        '选择变了就重画'
        自身.未保存=自身.脏()
        if callable(自身.变更):
            自身.变更()

    def 停止(自身):
        '关掉之后不再轮询'
        自身.已停=True

    def 层级(自身)->object:
        '所有者挑的档，否则是记录对上的那一档'
        if 自身.挑选层级 is not None:
            return 自身.挑选层级
        return 读已存层级(自身.提供,自身.存下能力)['tier']

    def 过期选择(自身)->object:
        '记录对不上任何一档'
        return 读已存层级(自身.提供,自身.存下能力)['stale']

    def 分享模式(自身)->object:
        '所有者挑的会话权限，否则是宿主报的'
        if 自身.挑选模式 is not None:
            return 自身.挑选模式
        return 自身.已存权限.get('mode')

    def 分享分叉(自身)->bool:
        '所有者挑的分叉，否则是宿主报的'
        if 自身.挑选分叉 is not None:
            return 自身.挑选分叉
        return 自身.已存权限.get('fork') is True

    def 脏(自身)->bool:
        '和宿主记录比。挑了同一个值不算没保存'
        档脏=False
        if 自身.挑选层级 is not None:
            档脏=相同键(
                选择键(层级选择(自身.提供,自身.层级())),
                选择键(自身.存下能力),
            ) is not True
        return 档脏 or 自身.分享模式()!=自身.已存权限.get('mode') or 自身.分享分叉()!=(自身.已存权限.get('fork') is True) or (自身.挑选到期 and 自身.存下到期 is not None)

    def 选择变了(自身):
        '换选择时清掉上一次保存的结果'
        自身.保存提示=''
        自身.保存错误=''
        自身.已警告丢弃=False

    def 挑层级(自身,层级:object):
        '记下端点档'
        自身.选择变了()
        自身.挑选层级=层级
        自身.通知()

    def 挑模式(自身,模式:object):
        '记开会话权限'
        自身.选择变了()
        自身.挑选模式=模式
        自身.通知()

    def 挑分叉(自身,分叉:object):
        '记下分叉开关'
        自身.选择变了()
        自身.挑选分叉=分叉 is True
        自身.通知()

    def 清除到期(自身):
        '保存时请宿主去掉截止时间'
        自身.选择变了()
        自身.挑选到期=True
        自身.通知()

    def 警告丢弃(自身):
        '第一次关闭只警告'
        自身.已警告丢弃=True
        自身.通知()

    def 采纳已存(自身,分享:object):
        '按宿主记录填字段。所有者自己的选择留着'
        自身.访问=分享类型工具.读访问(所有者分享工具.字段(分享,'access'))
        模式=读会话模式(所有者分享工具.字段(分享,'sessionMode'))
        权限={'fork':所有者分享工具.字段(分享,'allowsFork') is True}
        if 模式 is not None:
            权限['mode']=模式
        自身.已存权限=权限
        自身.存下能力=分享类型工具.读能力组(所有者分享工具.字段(分享,'viewerCapabilities'))
        自身.存下到期=所有者分享工具.字段(分享,'expiresAt')

    def 采纳分享(自身,分享:object):
        '整份记录换掉，并清掉还没保存的选择'
        自身.权限分享=所有者分享工具.字段(分享,'shareId')
        自身.可编辑分享=自身.权限分享
        if callable(自身.采纳链接):
            自身.采纳链接(所有者分享工具.字段(分享,'link'))
        自身.采纳已存(分享)
        自身.挑选层级=None
        自身.挑选模式=None
        自身.挑选分叉=None
        自身.挑选到期=False
        自身.已警告丢弃=False
        自身.通知()

    def 读分享记录(自身,分享标识:object)->object:
        '按宿主列出来的那一份确认'
        try:
            结果=所有者分享工具.调用分享(自身.分享,'list')
            成功,数据,_=所有者分享工具.读远程(结果)
            if 成功 is not True:
                return None
            分享列=所有者分享工具.字段(数据,'shares') or []
            for 一项 in 分享列:
                if 所有者分享工具.字段(一项,'shareId')==分享标识:
                    return 一项
        except Exception:
            return None
        return None

    def 刷新分享(自身,分享标识:object):
        '保存成功后再读一次宿主记录'
        新鲜=自身.读分享记录(分享标识)
        if 新鲜 is not None:
            自身.采纳分享(新鲜)

    def 保存权限(自身):
        '权限和端点分两次写。端点失败时权限已经在宿主上'
        #正在保存或没有分享就停
        分享标识=自身.可编辑分享
        if 自身.保存中 or 分享标识 is None:
            return
        自身.保存中=True
        自身.保存提示=''
        自身.保存错误=''
        自身.通知()

        #先写权限。失败就停在这一次
        权限已存=False
        try:
            请求={'shareId':分享标识,'allowsFork':自身.分享分叉()}
            模式=自身.分享模式()
            if 模式 is not None:
                请求['sessionMode']=模式
            if 自身.挑选到期:
                请求['ttlMinutes']=None
            权限=所有者分享工具.调用分享(自身.分享,'updatePermissions',请求)
            成功,_,_=所有者分享工具.读远程(权限)
            if 成功 is not True:
                自身.保存错误=分享选项工具.获取文案(自身.译函数,'dialog.permissions.failed')
            else:
                权限已存=True

                #权限已在宿主上，再写端点
                端点好=True
                if len(自身.提供)>0:
                    端点=所有者分享工具.调用分享(自身.分享,'setCapabilities',{
                        'shareId':分享标识,
                        'capabilities':层级选择(自身.提供,自身.层级()),
                    })
                    端点好,_,_=所有者分享工具.读远程(端点)
                if 端点好 is not True:
                    自身.保存错误=分享选项工具.获取文案(自身.译函数,'dialog.permissions.partial')
                    新鲜=自身.读分享记录(分享标识)
                    if 新鲜 is not None:
                        自身.采纳已存(新鲜)
                else:

                    #两次都成了就换成本地记录
                    已存={'fork':自身.分享分叉()}
                    if 模式 is not None:
                        已存['mode']=模式
                    自身.已存权限=已存
                    自身.存下能力=层级选择(自身.提供,自身.层级())
                    自身.挑选层级=None
                    自身.挑选模式=None
                    自身.挑选分叉=None
                    自身.挑选到期=False
                    自身.已警告丢弃=False
                    自身.保存提示=分享选项工具.获取文案(自身.译函数,'dialog.permissions.saved')
                    自身.刷新分享(分享标识)
        except Exception:
            #权限没写上是整单失败，写上了只算部分失败
            if 权限已存 is not True:
                自身.保存错误=分享选项工具.获取文案(自身.译函数,'dialog.permissions.failed')
            else:
                自身.保存错误=分享选项工具.获取文案(自身.译函数,'dialog.permissions.partial')
                新鲜=自身.读分享记录(分享标识)
                if 新鲜 is not None:
                    自身.采纳已存(新鲜)
        finally:
            自身.保存中=False
            自身.通知()

    def 采纳创建(自身,创建结果:object,报出模式:object,允许分叉:object):
        '创建回答先占住字段，再按列表读回'
        自身.访问=分享类型工具.读访问(所有者分享工具.字段(创建结果,'access'))
        权限={'fork':允许分叉 is True}
        if 报出模式 is not None:
            权限['mode']=报出模式
        自身.已存权限=权限
        自身.存下能力=[]
        自身.存下到期=None
        自身.挑选层级=None
        自身.挑选模式=None
        自身.挑选分叉=None
        自身.挑选到期=False
        自身.保存提示=''
        自身.保存错误=''
        自身.刷新分享(所有者分享工具.字段(创建结果,'shareId'))

    def 装载列表(自身):
        '第一次见到这个会话的分享就采纳。有未保存的选择时轮询不盖'
        if 自身.已停:
            return
        try:
            结果=所有者分享工具.调用分享(自身.分享,'list')
        except Exception:
            return
        if 自身.已停:
            return
        成功,数据,_=所有者分享工具.读远程(结果)
        if 成功 is not True:
            return
        现有=None
        for 一项 in 所有者分享工具.字段(数据,'shares') or []:
            if 所有者分享工具.字段(一项,'sessionId')==自身.会话标识:
                现有=一项
        if 现有 is None:
            return
        if callable(自身.采纳链接):
            自身.采纳链接(所有者分享工具.字段(现有,'link'))
        自身.访问=分享类型工具.读访问(所有者分享工具.字段(现有,'access'))
        if 自身.权限分享!=所有者分享工具.字段(现有,'shareId'):
            自身.保存提示=''
            自身.保存错误=''
            自身.采纳分享(现有)
            return
        if 自身.未保存 is not True:
            自身.采纳分享(现有)

    def 装载提供(自身):
        '读一次当前插件提供的端点。读不到就当没有'
        try:
            结果=所有者分享工具.调用分享(自身.分享,'capabilities')
        except Exception:
            return
        if 自身.已停:
            return
        成功,数据,_=所有者分享工具.读远程(结果)
        if 成功 is True:
            自身.提供=分享类型工具.读能力组(所有者分享工具.字段(数据,'capabilities'))
            自身.通知()

    def 启动(自身):
        '列表每 3 秒对一次。提供列表只读一次'
        def 跑提供():
            '不挡住打开'
            自身.装载提供()

        提供线=threading.Thread(target=跑提供)
        提供线.daemon=True
        提供线.start()

        def 轮询():
            '失败就留着上一份列表'
            while 自身.已停 is not True:
                自身.装载列表()
                步数=0
                while 步数<30 and 自身.已停 is not True:
                    time.sleep(0.1)
                    步数=步数+1

        线程=threading.Thread(target=轮询)
        线程.daemon=True
        线程.start()
