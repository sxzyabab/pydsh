'按一次启动采样的本机事实决定挂 native 还是 browse。页面由 pywebbridge 画'

__all__=['解析目录选择后端']

def 环境有值(环境值):
    '已设置且不是空字符串才算有显示环境。空字符串按未设置'
    if 环境值 is None or 环境值=='':
        return False
    return True

def 解析目录选择后端(事实):
    'SSH 拉起，或本机没有可服务的显示时为 browse，否则为 native'
    #远程会话没有本机对话框
    if 事实['ssh']:
        return 'browse'
    #macOS 和 Windows 的原生选择器不看显示环境
    平台=事实['platform']
    if 平台=='darwin' or 平台=='win32':
        return 'native'
    #Linux 还要有可驱动的选择器，以及 DISPLAY 或 WAYLAND_DISPLAY
    if 平台!='linux' or not 事实['linuxChooser']:
        return 'browse'
    环境=事实['env']
    if 环境有值(环境.get('DISPLAY')) or 环境有值(环境.get('WAYLAND_DISPLAY')):
        return 'native'
    return 'browse'
