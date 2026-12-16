'插件管理的显示句'
import urllib.parse

__all__=[
    '取中文文本','注册表信息','注册表名单','错误说明',
    '包展示信息','行展示信息','重启说明','提示说明',
    '输入问题句','包状态','可更新',
]

官方npm主机='registry.npmjs.org'

def 取中文文本(文本):
    '本地化对象取 zh。字符串原样。不读英文'
    if isinstance(文本,str):
        return 文本
    if isinstance(文本,dict) and isinstance(文本.get('zh'),str):
        return 文本['zh']
    return ''

def 注册表信息(注册表,已解析):
    '官方源按名，已知镜像按名，其余按主机。pnpm 自有配置读它所命名的地址'
    网址=已解析 if 注册表 is None else 注册表
    if 网址 is None:
        return {'name':'默认安装源','host':官方npm主机}
    try:
        解析=urllib.parse.urlparse(网址)
        主机=解析.hostname or 网址
        if 解析.port is not None:
            主机=主机+':'+str(解析.port)
    except ValueError:
        主机=网址
    if 主机==官方npm主机:
        名称='npm 官方源'
    elif 主机=='registry.npmmirror.com':
        名称='中国大陆镜像源'
    else:
        名称=主机
    return {'name':名称,'host':主机}

def 注册表名单(注册表列,已解析):
    '按中文名单分隔符拼注册表名'
    名列=[注册表信息(项,已解析)['name'] for 项 in 注册表列]
    return '、'.join(名列)

def 错误说明(错误):
    '拒码对应的中文句。操作错误优先用 Host 诊断'
    # 不兼容时逐包点名，安装中与已装上的补救不同
    if 错误['code']=='incompatible-version':
        点名=错误['incompatible'] if 'incompatible' in 错误 and 错误['incompatible'] is not None else []
        if len(点名)==0:
            句列=['这个插件与当前 DSH 版本不兼容，运行它可能导致崩溃或数据丢失。']
        else:
            句列=[]
            for 插件 in 点名:
                要求=[]
                for 名,范围 in 插件['requirements'].items():
                    要求.append(名+' '+范围)
                句列.append(f"{插件['name']}@{插件['version']} 与 DSH {插件['runtimeVersion']} 不兼容（要求 {', '.join(要求)}），运行它可能导致崩溃或数据丢失。")
        if 错误.get('installing') is True:
            补救='请安装与当前 DSH 兼容的插件版本。'
        else:
            补救='请卸载后重新安装与当前 DSH 兼容的版本。'
        return ''.join(句列+[补救])
    # 其余拒码各一句
    码=错误['code']
    if 码=='operation-error':
        诊断=错误.get('diagnostic')
        if 诊断 is None or 诊断=='':
            return 'Host 报告了一个错误'
        return 诊断
    if 码=='management-required':
        return '插件管理所需，不能停用或卸载'
    if 码=='unaddressable':
        return '当前 profile 的 patch 无法唯一定位这一项'
    if 码=='unknown-plugin':
        return '找不到该插件'
    if 码=='invalid-spec':
        return '请输入有效的包名或地址'
    if 码=='already-installed':
        return '这个包已经安装；要安装其他版本，请先卸载它'
    if 码=='ambiguous-install':
        return '无法从依赖变更中确定安装了哪一个包'
    if 码=='not-bundle':
        return '这个包没有声明组合包，不能作为插件管理'
    if 码=='not-removable':
        return '这个包不属于当前 profile，或者是插件管理所需的组件'
    if 码=='stop-profile':
        return '这个 profile 没有启用 HMR，正在使用的包要停止后用 dsh plugin 卸载'
    if 码=='bundle-in-use':
        return '其他配置仍在使用这个组合包的组件，请先停用它们'
    if 码=='stale-approval':
        return '待允许的安装脚本列表已变化，请重新安装以刷新'
    raise KeyError(码)

def 包展示信息(包,解析文本):
    '包的显示名、说明，以及是否实验包。技术名不变'
    元=包.get('meta')
    标题=包['name'] if 元 is None or 元.get('title') is None else 解析文本(元['title'])
    说明=None
    if 元 is not None and 元.get('description') is not None:
        解析=解析文本(元['description'])
        if 解析!='':
            说明=解析
    return {
        'title':标题,
        'description':说明,
        'beta':包['name'].startswith('@deepseek-ai/dsh-experimental-'),
    }

def 行展示信息(行,解析文本):
    '行的显示名和说明。没有标题时用完整模块名'
    元=行.get('meta')
    标题=行['moduleName'] if 元 is None or 元.get('title') is None else 解析文本(元['title'])
    说明=None
    if 元 is not None and 元.get('description') is not None:
        解析=解析文本(元['description'])
        if 解析!='':
            说明=解析
    return {'title':标题,'description':说明}

def 重启说明(键,原因):
    '重启提示带上原因。Host 没给原因时仍要求重启'
    if 原因 is None:
        原因句=''
    elif 原因=='no-hmr':
        原因句='这个 profile 只在启动时应用更改。'
    elif 原因=='package-moved':
        原因句='已安装的插件包解析到了另一个目录，或者更改替换了 DSH 安装自带的包。从其他位置安装前请先卸载。'
    elif 原因=='host-module':
        原因句='更改涉及 DSH 自身已加载的模块。'
    elif 原因=='unmanaged-plugin':
        原因句='更改涉及一个不受插件列表管理的插件。'
    elif 原因=='module-comparison':
        原因句='DSH 无法将已加载的插件与磁盘上的文件进行比较。'
    else:
        raise KeyError(原因)
    if 键=='restartNotice':
        句='请重启 DSH 使更改生效。'+原因句
    elif 键=='installDoneRestart':
        句='已安装，请重启 DSH 加载它。'+原因句
    else:
        raise KeyError(键)
    return 句.rstrip()

def 提示说明(提示):
    '一条提示对应的中文句'
    # 重启、覆盖、取消、刷新和安装结果直接成句
    种类=提示['kind']
    if 种类=='restart':
        return 重启说明('restartNotice',提示.get('reason'))
    if 种类=='overridden':
        return f"{提示['packageName']} 已保存，但被更高优先级的配置覆盖，当前未生效"
    if 种类=='cancelled':
        return '已取消安装，插件未启用，下载的文件可能保留'
    if 种类=='refresh-failed':
        return '刷新失败，请重试'
    if 种类=='install':
        结果=提示['outcome']
        if 结果=='done':
            return '插件安装已完成，可查看安装结果。'
        if 结果=='failed':
            return '插件安装失败，可查看安装详情。'
        if 结果=='unconfirmed':
            return '安装状态暂未确认，请查看安装任务了解详情。'
        if 结果=='applying':
            return '安装已进入收尾阶段，无法取消，可查看安装进度。'
        if 结果=='unknown':
            return '未能获取安装结果，请检查插件列表。'
        raise KeyError(结果)
    # 启用、停用、卸载失败时套上拒码说明
    if 提示.get('code') is None:
        原因=提示['reason']
    else:
        错误={'code':提示['code'],'diagnostic':提示['reason']}
        if 'incompatible' in 提示 and 提示['incompatible'] is not None:
            错误['incompatible']=提示['incompatible']
        原因=错误说明(错误)
    if 原因=='':
        原因='Host 报告了一个错误'
    原因文='' if 原因 is None else str(原因)
    动作=提示['action']
    if 动作=='enable':
        return '启用失败：'+原因文
    if 动作=='disable':
        return '停用失败：'+原因文
    if 动作=='uninstall':
        return '卸载失败：'+原因文
    if 动作=='rowEnable':
        return '组件启用失败：'+原因文
    if 动作=='rowDisable':
        return '组件停用失败：'+原因文
    raise KeyError(动作)

def 输入问题句(问题,已解析):
    '检查拒绝时字段下的一句'
    问过=问题['registries'] if 问题.get('registries') is not None else []
    if 问题['problem']=='network' and len(问过)>1:
        return f"所有安装源都无法连接（已尝试：{注册表名单(问过,已解析)}），请检查网络或代理设置，或更换安装源"
    种类=问题['problem']
    原因=问题['reason']
    if 种类=='invalid-spec':
        return f'无法识别这个包名或地址：{原因}'
    if 种类=='already-installed':
        return '该插件已安装。如需升级，请卸载后重新安装'
    if 种类=='shipped':
        return '该插件随 DSH 提供，升级 DSH 即可获得新版本'
    if 种类=='not-found':
        return '未找到相关插件'
    if 种类=='not-a-package':
        return '该路径不存在或不是有效的插件包'
    if 种类=='not-a-bundle':
        return f'这个包没有声明组合包，无法作为插件安装：{原因}'
    if 种类=='network':
        return '无法连接插件源，请检查网络后重试'
    if 种类=='unknown':
        return f'无法获取插件信息：{原因}'
    raise KeyError(种类)

def 包状态(包):
    '卡片状态：异常、运行或关闭'
    if 包.get('error') is not None:
        return 'problem'
    if 包.get('enabled') is True:
        return 'running'
    return 'disabled'

def 可更新(包):
    '已安装且可移除，目录版本或 link 来源和当前不同'
    目标=包.get('installTarget')
    if 包.get('installed') is not True or 包.get('removable') is not True:
        return False
    if 包.get('availability')=='installation' or 目标 is None:
        return False
    if 包.get('version')!=目标.get('version'):
        return True
    来源=包.get('source')
    是链接=目标['spec'].startswith('link:') or (isinstance(来源,str) and 来源.startswith('link:'))
    return 是链接 and 来源!=目标['spec']
