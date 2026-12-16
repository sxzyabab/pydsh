'盖在沙盒模式和审批策略上的权限预设。预设层只负责把两个旋钮写成同一档，自己不拦截命令'
from ...依赖.cordis import 服务
from ...依赖.schemastery import 字符串字段,常量字段,复合类型字段
from ...配置.配置 import 安装设置段,设置命名空间
from ...沙盒.沙盒策略 import 生效沙盒模式,设沙盒模式
from ..用户审批 import 生效审批策略,设审批策略
from .异常 import 权限预设错误

自定义预设='custom'
自动预设='auto'
自动预设捆={
    'sandbox':'danger-full-access',
    'approval':'never',
}
权限设置命名空间=设置命名空间('permission')
默认预设表={
    'workspace-write':{
        'sandbox':'workspace-write',
        'approval':'ask',
        'name':'workspace-write',
        'description':'可在工作区和允许的临时目录内写入；更宽的重试需要审批。',
    },
    'danger-full-access':{
        'sandbox':'danger-full-access',
        'approval':'never',
        'name':'danger-full-access',
        'description':'完整文件访问，没有审批提示。',
    },
}
配置模式={
    'defaultPreset':字符串字段(),
}
空旋钮={'preset':None,'sandbox':None,'approval':None}
权限选择投影模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'currentValue':{'type':'string','minLength':1},
    },
    'required':['currentValue'],
}

def 生效权限预设(事件列表):
    '日志里最后一次所选预设。从没选过则是 None'
    if 事件列表 is None:
        return None
    for 事件 in reversed(事件列表):
        if 事件['type']=='permission/preset':
            return 事件['data']['preset']
    return None

def 应用旋钮事件(状态,事件):
    '投影用的单事件转移。跟权限无关的事件原样交回同一个状态'
    种类=事件['type']
    数据=事件['data'] if 'data' in 事件 else None
    if 种类=='permission/preset':
        return {'preset':数据['preset'],'sandbox':状态['sandbox'],'approval':状态['approval']}
    if 种类=='sandbox/mode':
        return {'preset':状态['preset'],'sandbox':数据['mode'],'approval':状态['approval']}
    if 种类=='approval/policy':
        return {'preset':状态['preset'],'sandbox':状态['sandbox'],'approval':数据['policy']}
    return 状态

def 重放旋钮(事件列表):
    '把整份日志收成预设、沙盒、审批三个覆盖值'
    状态=空旋钮
    if 事件列表 is None:
        return 状态
    for 事件 in 事件列表:
        状态=应用旋钮事件(状态,事件)
    return 状态

def 空设置变更():
    '改默认预设只影响以后新建的会话，已打开的会话不动'
    return None

class 权限预设插件(服务):
    '部署上的预设表和写入路径。两个旋钮对不上任何一档时，当前值是 custom'
    Config=配置模式
    依赖=['shell','approval','sessions']
    def __init__(自身,ctx,配置=None):
        '以 permissionPresets 名安装。没有沙盒的执行器不能挂这个插件'
        #custom 与 auto 是保留名，执行器还必须带沙箱
        if 配置 is None:
            配置={}
        super().__init__(ctx,'permissionPresets')
        预设表=配置['presets'] if 'presets' in 配置 else None
        if 预设表 is None:
            预设表=默认预设表
        自身.预设表=dict(预设表)
        自身.自动准入=None
        if 自定义预设 in 自身.预设表:
            raise 权限预设错误(f'permission: "{自定义预设}" 保留给派生出来的“不是预设”状态，不能用作表项名称')
        if 自动预设 in 自身.预设表:
            raise 权限预设错误(f'permission: "{自动预设}" 是保留名，不能用作已配置预设的名称')
        if 自身.ctx.shell.沙箱模式 is None:
            raise 权限预设错误(
                'permission: 挂载的 bash 执行器不提供沙箱限制（没有 sandboxMode）— '
                '预设自带沙箱模式，把它组合到无限制执行器上属于配置错误')
        #默认档必须解析得了，并写进 permission 设置段
        推导默认=自身.派生(空旋钮)
        显式默认=配置['defaultPreset'] if 'defaultPreset' in 配置 else None
        默认预设名=推导默认 if 显式默认 is None else 显式默认
        if 默认预设名==自定义预设:
            raise 权限预设错误('permission: 组合出的沙箱与审批默认值对不上任何预设；请显式配置 defaultPreset')
        自身.解析(默认预设名)
        基础设置={'defaultPreset':默认预设名}
        def 获取基础设置():
            return 基础设置
        自身.默认设置源=获取基础设置
        预设选项=[]
        for 预设名 in 自身.名表:
            捆=自身.预设表[预设名]
            标签=捆['name'] if 'name' in 捆 else None
            if 标签 is not None:
                选项=常量字段(预设名,描述=标签)
            else:
                选项=常量字段(预设名)
            预设选项.append(选项)
        设置模式={
            'defaultPreset':复合类型字段(*预设选项,可空=False),
        }
        def 设源(当前):
            自身.默认设置源=当前
        安装设置段(ctx,权限设置命名空间,设置模式,基础设置,{
            'setSource':设源,
            'onChange':空设置变更,
        })
        #已有会话和新会话都钉上初始权限
        def 会话已创建(派发对象,会话):
            '新会话钉上初始权限。第一参是作用域载体'
            自身.钉初始权限(会话)
        ctx.监听('session/created',会话已创建)
        for 会话 in ctx.sessions.列出():
            自身.钉初始权限(会话)
        #三个旋钮收成 permissions 投影里的当前预设
        def 投影初态():
            return dict(空旋钮)
        def 投影视图(状态):
            return {'currentValue':自身.派生(状态)}
        def 投影安装(投影上下文,*位置参数):
            投影上下文.sessionProjections.登记({
                'key':'permissions',
                'schema':权限选择投影模式,
                'init':投影初态,
                'apply':应用旋钮事件,
                'view':投影视图,
                'stateVersion':1,
            })
        ctx.依赖启动(['sessionProjections'],投影安装)
        #permission 命令报告当前档，或按参数切换
        def 命令安装(命令上下文,*位置参数):
            def 处理(调用):
                '空参数报告当前预设，否则切到这一档'
                智能体=调用['agent']
                原文=调用['rawInput'] if 'rawInput' in 调用 else ''
                if 原文 is None:
                    原文=''
                预设名=原文.strip()
                if 预设名=='':
                    return {'kind':'success','text':f'当前预设 {自身.当前(智能体.session.events)}（可用：{", ".join(自身.名表)}）'}
                if 预设名 not in 自身.名表:
                    return {'kind':'error','text':f'未知预设 "{预设名}"（可用：{", ".join(自身.名表)}）'}
                def 写入审批(策略):
                    自身.ctx.approval.设策略(智能体,策略)
                自身.应用(智能体.session,预设名,写入审批)
                return {'kind':'success','text':f'预设 {预设名}'}
            命令上下文.commands.登记({
                'definitionId':'@deepseek-ai/dsh-permission-presets',
                'name':'permission',
                'description':'切换权限预设（沙箱模式与审批策略）',
                'input':{'hint':'<preset>'},
                'handler':处理,
            })
        ctx.依赖启动(['commands'],命令安装)

    @property
    def 名表(自身):
        '配置表的声明顺序。Auto 在线时排在最后'
        名列表=list(自身.预设表.keys())
        if 自身.自动准入 is not None:
            名列表.append(自动预设)
        return 名列表

    def 目录(自身):
        '当前进程能切到的预设，给会话界面用'
        return {'options':[自身.选项于(预设名) for 预设名 in 自身.名表]}

    def 登记自动(自身,准入):
        '在调用方的生命周期里挂上 Auto。重复登记拒绝'
        def 安装():
            if 自身.自动准入 is not None:
                raise 权限预设错误('permission: 预设 "auto" 已经登记过了')
            自身.自动准入=准入
            自身.发出目录已变()
            def 拆除():
                自身.自动准入=None
                自身.发出目录已变()
            return 拆除
        return 自身.ctx.副作用(安装,'permissionPresets.registerAuto()')

    @property
    def 默认预设(自身):
        '以后新建会话用的预设'
        return 自身.默认设置源()['defaultPreset']

    def 当前(自身,事件列表):
        '这份日志现在对上的预设名'
        return 自身.派生(重放旋钮(事件列表))

    def 派生(自身,状态):
        '先保住仍对得上的上次选择，再按表序取第一档，都不中就是 custom'
        沙盒=状态['sandbox']
        if 沙盒 is None:
            沙盒=自身.ctx.shell.沙箱模式
        审批=状态['approval']
        if 审批 is None:
            审批=自身.ctx.approval.读取配置审批()
        def 匹配(规格):
            return 规格['sandbox']==沙盒 and 规格['approval']==审批
        上次=状态['preset']
        if 上次 is not None:
            规格=自身.规格于(上次)
            if 规格 is not None and 匹配(规格):
                return 上次
        for 预设名,规格 in 自身.预设表.items():
            if 匹配(规格):
                return 预设名
        return 自定义预设

    def 解析(自身,预设名):
        '按名字取旋钮捆。不在表里，Auto 也不在线，就抛错'
        规格=自身.规格于(预设名)
        if 规格 is None:
            raise 权限预设错误(f'permission: 未知预设 "{预设名}"（已知：{", ".join(自身.名表)}）')
        return 规格

    def 选项于(自身,预设名):
        '一条给界面的选项。custom 用固定文案，不进可切换表'
        if 预设名==自定义预设:
            return {'value':自定义预设,'name':'自定义','description':'当前沙箱与审批设置不匹配任何预设。'}
        规格=自身.解析(预设名)
        展示=规格['name'] if 'name' in 规格 else None
        if 展示 is None:
            展示=预设名
        结果={'value':预设名,'name':展示}
        if 'description' in 规格 and 规格['description'] is not None:
            结果['description']=规格['description']
        return 结果

    def 设(自身,会话,预设名):
        '初始化路径：审批只写事件，不往模型输入里插切换句'
        def 写入审批(策略):
            设审批策略(会话,策略)
        自身.应用(会话,预设名,写入审批)

    def 应用(自身,会话,预设名,设审批):
        '先写预设选择，再按调用方给的写入器改已经变化的旋钮。重选当前档什么都不追加'
        规格=自身.解析(预设名)
        if 预设名==自动预设 and 自身.自动准入 is not None:
            自身.自动准入()
        当前=自身.当前(会话.events)
        事件列表=会话.events
        生效沙盒=生效沙盒模式(事件列表)
        if 生效沙盒 is None:
            生效沙盒=自身.ctx.shell.沙箱模式
        生效审批=生效审批策略(事件列表)
        if 生效审批 is None:
            生效审批=自身.ctx.approval.读取配置审批()
        if 当前!=预设名:
            会话.追加('permission/preset',{'preset':预设名})
        if 规格['sandbox']!=生效沙盒:
            设沙盒模式(会话,规格['sandbox'])
        if 规格['approval']!=生效审批:
            设审批(规格['approval'])

    def 钉初始权限(自身,会话):
        '发布前补上缺的预设、沙盒和审批。已有事实的会话只补缺的那几条'
        #从日志读预设、沙盒、审批，以及有没有播种结束
        事件列表=会话.events
        生效预设=生效权限预设(事件列表)
        沙盒=生效沙盒模式(事件列表)
        审批=生效审批策略(事件列表)
        已播种=False
        扫描=事件列表 if 事件列表 is not None else []
        for 事件 in 扫描:
            if 事件['type']=='session/end-seed':
                已播种=True
                break
        #恢复 auto 时，集成必须还在线
        if 生效预设==自动预设:
            if 自身.自动准入 is None:
                raise 权限预设错误('permission: 没有活跃的集成，无法恢复预设 "auto"')
            自身.自动准入()
        #三条都空且未播种时写下默认档
        if 生效预设 is None and 沙盒 is None and 审批 is None and not 已播种:
            预设名=自身.默认预设
            规格=自身.解析(预设名)
            会话.追加('permission/preset',{'preset':预设名})
            设沙盒模式(会话,规格['sandbox'])
            设审批策略(会话,规格['approval'])
            return
        #对得上某一档时补记预设，沙盒和审批缺了才写
        状态={'preset':生效预设,'sandbox':沙盒,'approval':审批}
        生效=自身.派生(状态)
        if 生效预设 is None and 生效!=自定义预设:
            会话.追加('permission/preset',{'preset':生效})
        if 沙盒 is None:
            设沙盒模式(会话,自身.ctx.shell.沙箱模式)
        if 审批 is None:
            设审批策略(会话,自身.ctx.approval.读取配置审批())

    def 发出目录已变(自身):
        '目录变了。订阅者自己再读一遍完整目录'
        自身.ctx.广播('permission-presets/catalog-changed')

    def 规格于(自身,预设名):
        '表里的档，或当前在线的 Auto。都不是则是 None'
        if 预设名 in 自身.预设表:
            return 自身.预设表[预设名]
        if 预设名==自动预设 and 自身.自动准入 is not None:
            return 自动预设捆
        return None

__all__=[
    '自定义预设','自动预设','权限设置命名空间','默认预设表','配置模式','空旋钮',
    '权限选择投影模式','生效权限预设','应用旋钮事件','重放旋钮',
    '权限预设错误','权限预设插件',
]
default=权限预设插件
