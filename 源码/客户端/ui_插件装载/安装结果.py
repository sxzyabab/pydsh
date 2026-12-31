'安装对话框的进行中、完成和失败一页'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,code,div,h2,h3,li,p,section,span,ul
lazy from ..ui_基础界面组件 import (
    描边图标集,
    具名图标,
)
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 状态点标记
lazy from .常量 import 样式模块
lazy from .构件 import 图标工具
lazy from .骨架 import 主体行,主体块
lazy from .呈现 import 管理错误,注册表展示,重启说明
lazy from .装载存储 import 注册表工具
if 仅类型检查:
    from .安装对话框 import 安装对话框规格
    from .装载存储 import 安装失败,安装状态

__all__=['结果页']

#各阶段的一句标题。不在这张表里的阶段说明应答越过了约定
阶段标题=frozendict({
    'starting':'正在准备安装…',
    'running':'插件安装中…',
    'cancelling':'正在停止安装…',
    'applying':'正在应用配置，请稍候…',
    'unconfirmed':'安装状态尚未确认',
    'unknown':'未能获取安装结果',
    'done':'已安装',
    'failed':'插件安装失败',
})

#失败种类对应的中文句
失败种类句=frozendict({
    'pnpm-missing':'没有找到 pnpm，无法安装',
    'timeout':'安装超时',
    'not-found':'未找到相关插件',
    'no-matching-version':'没有匹配的版本',
    'network':'网络连接失败',
    'disk-full':'磁盘空间不足，安装已停止',
    'permission':'没有写入权限，无法安装',
    'build-blocked':'有依赖的安装脚本需要你允许后才能继续',
    'integrity':'下载的安装包校验失败',
    'unknown':'安装命令失败，原因见安装详情',
})

#取消中的失败改叫已取消
阶段失败文=frozendict({'cancelling':'已取消'})


class 向导说明(p):
    '安装向导里的一句说明。警告时带 alert'
    def __init__(自身,文本:str,角色:str|None=None):
        属性={'data-dsh-css':样式模块,'class':'wizardSub'}
        if 角色 is not None:
            属性['role']=角色
        super().__init__(属性,文本)


class 结果句(p):
    '安装结果的一句话。警告用变色类'
    def __init__(自身,文本:str,警告:bool=False):
        super().__init__({
            'data-dsh-css':样式模块,
            'class':'resultWarn' if 警告 else 'result',
            'role':'status',
        },文本)


class 终端文案:
    '终端块要的全部文案。取消中的失败改叫已取消'

    @staticmethod
    def 全部(阶段:str)->dict:
        '这一阶段终端块的文案表'
        # 行号、信号、退出码和展开文案
        def 命令行(行号:int)->str:
            '命令行的无障碍名'
            return f'命令第 {行号} 行'

        def 信号(信号名:object)->str:
            '信号的无障碍名'
            return f'信号 {信号名}'

        def 退出码(码:object)->str:
            '退出码的无障碍名'
            return f'退出码 {码}'

        def 展开名(隐:int)->str:
            '展开其余行的无障碍名'
            return f'展开其余 {隐} 行'

        def 展开文(隐:int)->str:
            '展开其余行'
            return f'… 其余 {隐} 行'

        终文={
            'commandLine':命令行,
            'signal':信号,
            'exitCode':退出码,
            'noExitCode':'未正常退出',
            'running':'运行中',
            'failed':阶段失败文.get(阶段,'失败'),
            'done':'已完成',
            'copy':'复制',
            'copied':'复制成功',
            'noOutput':'无输出',
            'collapseAria':'收起输出',
            'collapse':'收起',
            'expandAria':展开名,
            'expand':展开文,
        }
        return 终文


class 结果页:
    '安装中、完成和失败这一页的画法与它的三句状态文'

    @staticmethod
    def 不确定文(失败:安装失败|None,阶段:str)->str|None:
        '失败记录里的不确定态对应的一句。没有不确定态时返回 None'
        if 失败 is None or 失败.不确定 is None:
            return None
        if 失败.不确定=='result':
            return f"未收到安装结果，请核对安装状态。{失败.原因}"
        if 失败.不确定=='cancellation':
            if 阶段=='applying':
                return f'取消请求未得到确认；安装已进入收尾阶段，请等待结果。{失败.原因}'
            return f'尚未确认安装已停止，请重试取消或等待安装结果。{失败.原因}'
        if 失败.不确定=='acceptance':
            return '正在等待后端接收安装任务，收到确认后会自动重试取消。'
        return None

    @staticmethod
    def 失败说明(安装:安装状态)->str:
        '失败阶段的那一句。兼容性拒绝优先于 pnpm 分类'
        失败=安装.失败
        if 失败 is None:
            return '安装命令失败，原因见安装详情'
        #兼容性拒绝优先于 pnpm 分类
        if 失败.码=='incompatible-version':
            return 管理错误(码=失败.码,不兼容=失败.不兼容).说明(安装中=True)
        脚本待允许=失败.待允许构建
        if 失败.种类=='build-blocked' and len(脚本待允许)==0:
            return '有依赖的安装脚本被 pnpm 拦下，请在 profile 的 pnpm-workspace.yaml 的 allowBuilds 中放行后重试'
        if 失败.失败点=='spec-host' and 安装.主体 is not None and 安装.主体.主机 is not None:
            return (f'无法连接 {安装.主体.主机}。GitHub 地址和 .tgz 直链不经过安装源，'
                '需要本机能直接访问它或配置代理；如果这个插件也发布到了 npm，请改填包名。')
        问过源=() if 安装.尝试 is None else 安装.尝试.注册表列
        if 失败.失败点=='registry' and 失败.种类 in ('network','timeout') and len(问过源)>1:
            已解析=None if 安装.注册表组 is None else 安装.注册表组.已解析
            名单=注册表工具.展示名单(问过源,已解析)
            return f"所有安装源都无法连接（已尝试：{名单}）。请检查网络或代理设置，或更换安装源后重试。"
        if 失败.种类 is not None:
            if 失败.种类 not in 失败种类句:
                raise KeyError(失败.种类)
            return 失败种类句[失败.种类]
        if 失败.码 is not None:
            return 管理错误(码=失败.码,诊断=失败.原因).说明()
        if 失败.原因=='':
            return '安装命令失败，原因见安装详情'
        return 失败.原因

    @staticmethod
    def 尝试句(安装:安装状态,待决:bool)->str|None:
        '正在换源重试时的一句。没有换源时返回 None'
        问过=安装.尝试
        if not 待决 or 问过 is None or not 问过.至少两个():
            return None
        已解析=None if 安装.注册表组 is None else 安装.注册表组.已解析
        上一名=注册表展示.从(问过.注册表列[-2],已解析).名称
        当前名=注册表展示.从(问过.注册表列[-1],已解析).名称
        return f'{上一名} 不可用，正在改用 {当前名} 重试（第 {len(问过.注册表列)} 个源，共 {问过.总数} 个）'

    @staticmethod
    def 画(规格:安装对话框规格,安装:安装状态,取坑:可调用)->dict:
        '安装中、完成和失败'
        阶段=安装.阶段
        if 阶段 not in 阶段标题:
            raise KeyError(阶段)
        标题=阶段标题[阶段]
        待决=安装.是否待决()
        可取消=阶段 in ('starting','running','unconfirmed')
        可停=可取消 or 阶段 in ('failed','unknown')
        失败=安装.失败
        待允许=() if 阶段!='failed' or 失败 is None else 失败.待允许构建
        可允许=len(待允许)>0
        可换源=(阶段=='failed' and not 可允许 and 失败 is not None
            and 失败.失败点=='registry' and 安装.已确认 is None)
        # 顶栏：返回编辑或取消，以及关闭
        头子=[]
        if 阶段=='done' or (安装.已确认 is not None and not 待决):
            头子.append(span({}))
        else:
            if 安装.已确认 is not None:
                返回文='取消'
                返回标签='取消'
            elif 待决:
                返回文='取消安装并返回编辑'
                返回标签='取消安装并返回编辑'
            else:
                返回文='编辑'
                返回标签='返回编辑'
            回子=[]
            左=图标工具.画(具名图标.左chevron14,16,隐藏=True)
            if 左 is not None:
                回子.append(左)
            回子.append(span({},返回文))

            def 点击_返回按钮(事件:object=None):
                '取消或回到编辑'
                规格.取消()

            头子.append(button({
                'type':'button',
                'class':'wizardBack',
                'data-dsh-css':样式模块,
                'aria-label':返回标签,
                'disabled':not 可停,
                '被点击时':点击_返回按钮,
            },*回子))
        关子=[]
        关图=图标工具.画(具名图标.关闭16,14)
        if 关图 is not None:
            关子.append(关图)

        def 点击_关闭按钮(事件:object=None):
            '关闭对话框'
            规格.关闭()

        头子.append(button({
            'type':'button',
            'class':'wizardClose',
            'data-dsh-css':样式模块,
            'aria-label':'取消安装并关闭' if 可取消 else '关闭',
            '被点击时':点击_关闭按钮,
        },*关子))
        头=div({'class':'wizardHead','data-dsh-css':样式模块},*头子)
        # 状态图标和标题
        盒内=[]
        盒额外={'aria-hidden':'true'}
        if 待决:
            盒额外['data-state']='ongoing'
            点=状态点标记(状态='ongoing',边长=28)
            if 点 is not None:
                盒内.append(点)
        elif 阶段=='done':
            盒额外['data-state']='done'
            勾=图标工具.画(描边图标集.勾圈,28)
            if 勾 is not None:
                盒内.append(勾)
        else:
            盒额外['data-state']='error'
            警=图标工具.画(具名图标.警告16,28)
            if 警 is not None:
                盒内.append(警)
        英雄子=[
            span({'data-dsh-css':样式模块,'class':'wizardIcon',**盒额外},*盒内),
            h2({'data-dsh-css':样式模块,'class':'wizardTitle','role':'alert' if 阶段=='failed' else 'status'},标题),
        ]
        if 阶段=='failed':
            英雄子.append(向导说明(结果页.失败说明(安装)))
        换源句=结果页.尝试句(安装,待决)
        if 换源句 is not None:
            英雄子.append(向导说明(换源句))
        未定文=结果页.不确定文(失败,阶段)
        if 未定文 is not None:
            英雄子.append(向导说明(未定文,'alert'))
        if 阶段=='unknown':
            英雄子.append(向导说明('后端当前没有此安装任务。请检查插件列表后再尝试安装。'))
        滚子=[div({'data-dsh-css':样式模块,'class':'wizardHero'},*英雄子)]
        # 主体块、允许脚本，以及完成后的几句结果
        主体=安装.主体
        if 主体 is not None:
            版本=主体.版本
            if 阶段=='done' and 安装.已安装版本 is not None:
                版本=安装.已安装版本
            滚子.append(主体块(主体行(
                规格=主体.规格 or 安装.规格,
                标题=安装.已确认.标题 if 安装.已确认 is not None else (主体.名称 or 主体.规格 or ''),
                说明=主体.说明文(),
                版本=版本 if 版本 is not None else (None if 安装.已确认 is None else 安装.已确认.版本),
                显示规格=安装.已确认 is not None,
            )))
        if 可允许:
            批子=[
                h3({'data-dsh-css':样式模块,'class':'approvalTitle'},'需要允许安装脚本'),
                p({'data-dsh-css':样式模块,'class':'approvalText'},'以下包声明了安装脚本，pnpm 默认不运行。'),
                ul({'class':'approvalList','data-dsh-css':样式模块},*[li({},code({},名)) for 名 in 待允许]),
                p({'data-dsh-css':样式模块,'class':'approvalText'},'允许后，脚本会以你的权限在本机运行，授权保存在当前 profile，之后不再询问。'),
                p({'data-dsh-css':样式模块,'class':'approvalCaution'},'只在信任这些包时允许。'),
            ]
            批子.append(按钮(
                '允许这些脚本并重试',
                变体='primary',附加类='wide',按下=规格.允许构建,
            ))
            滚子.append(section({'data-dsh-css':样式模块,'class':'approval','role':'group','data-install-approval':''},*批子))
        if 阶段=='done' and 安装.已安装 is None:
            滚子.append(结果句('安装完成，没有新增依赖。'))
        if 阶段=='done' and 安装.需重启 is True:
            滚子.append(结果句(重启说明.句('installDoneRestart',安装.重启原因),True))
        if 阶段=='done' and 主体 is not None and 主体.种类=='registry' and 主体.名称 is not None and 主体.版本 is not None and 安装.已安装版本 is not None and 安装.已安装版本!=主体.版本 and (1 if 安装.尝试 is None else len(安装.尝试.注册表列))==1:
            精确=主体.名称+'@'+主体.版本
            滚子.append(结果句(
                f'根据 pnpm 供应链安全策略（minimumReleaseAge），发布时间未满规定时长的版本不会被自动安装，因此本次安装的是 {安装.已安装版本}，而非最新版本 {主体.版本}。新发布的版本尚未经过该观察期，可能存在未被发现的恶意代码或缺陷。如确需使用 {主体.版本}，请先卸载当前版本，再安装 {精确} 以指定该版本。',True))
        if 阶段=='done' and len(安装.已允许构建)>0:
            滚子.append(结果句(
                f"已允许运行安装脚本：{', '.join(安装.已允许构建)}"))
        # 详情开关、核对、取消和重试；展开时列出终端
        详子=[span({},'收起安装详情' if 安装.详情展开 else '查看安装详情')]
        详箭=图标工具.画(描边图标集.下箭头,12,类名='detailsChevron',隐藏=True,模块=True)
        if 详箭 is not None:
            详子.append(详箭)

        def 点击_详情按钮(事件:object=None):
            '展开或收起安装详情'
            规格.切换详情()

        脚子=[button({
            'type':'button',
            'class':'detailsToggle',
            'data-dsh-css':样式模块,
            'aria-expanded':'true' if 安装.详情展开 else 'false',
            '被点击时':点击_详情按钮,
        },*详子)]
        if 失败 is not None and 失败.不确定=='result':
            脚子.append(按钮(
                '核对安装状态',
                变体='outline',尺寸='sm',附加类='footAction',按下=规格.核对,
            ))
        if 待决:
            脚子.append(按钮(
                '正在停止安装…' if 阶段=='cancelling' else '取消安装',
                变体='outline',尺寸='sm',附加类='footAction',
                禁用=not 可取消,按下=规格.取消,
            ))
        if 阶段=='failed' and not 可允许:
            组子=[]
            if 可换源:
                组子.append(按钮(
                    '更换安装源',
                    变体='outline',尺寸='sm',附加类='footAction',按下=规格.更换注册表,
                ))
            组子.append(按钮(
                '重试',
                变体='primary',尺寸='sm',附加类='footAction',按下=规格.运行,
            ))
            脚子.append(span({'data-dsh-css':样式模块,'class':'wizardActions'},*组子))
        滚子.append(div({'data-dsh-css':样式模块,'class':'wizardFoot'},*脚子))
        if 安装.详情展开 is True:
            第一=安装.运行表[0] if len(安装.运行表)>0 else None
            位子='无输出' if 第一 is None else f"安装位置：{第一.目录}"
            身子=[p({'data-dsh-css':样式模块,'class':'installLocation'},位子)]
            已解析=None if 安装.注册表组 is None else 安装.注册表组.已解析
            问过=安装.尝试
            序=0
            for 运行 in 安装.运行表:
                块子=[]
                if 问过 is not None and 序<len(问过.注册表列):
                    源名=注册表展示.从(问过.注册表列[序],已解析).名称
                    块子.append(p({'data-dsh-css':样式模块,'class':'attemptBadge'},f"第 {序+1} 次 · {源名}"))
                终端坑=取坑(运行.槽标识(序))
                if 终端坑 is not None:
                    块子.append(终端坑)
                身子.append(div({'data-dsh-css':样式模块,'class':'run'},*块子))
                序=序+1
            滚子.append(div({'data-dsh-css':样式模块,'class':'detailsBody'},*身子))
        # 完成或立即启用，交回对话框份额
        if 阶段=='done':
            if 安装.已安装 is not None and (安装.主体 is None or not 安装.主体.带选择()):
                滚子.append(按钮(
                    '立即启用',
                    变体='primary',附加类='wide',
                    禁用=安装.启用中 is True,按下=规格.启用刚装,
                ))
            else:
                滚子.append(按钮(
                    '完成',
                    变体='primary',附加类='wide',按下=规格.关闭,
                ))
        向导=div({'data-dsh-css':样式模块,'class':'wizard','data-install-phase':阶段},
            头,
            div({'data-dsh-css':样式模块,'class':'wizardScroll'},*滚子),
        )
        return {
            'open':安装.打开,'onClose':规格.关闭,
            'title':标题,'headless':True,'class':'installDialog','children':向导,
        }
