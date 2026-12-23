'直接移除和行内改键共用的失败句'
from __future__ import annotations

__all__=['快捷键读取失败','快捷键失败','套用']


def 套用(键:object,位置:object=None,重载:object=None,命令们:object=None)->object:
    '按失败种类给出中文。对不上就原样返回'
    if 键=='unsupported-key':
        return '暂不支持这个按键。'
    if 键=='reserved':
        return '此组合由系统或文本编辑操作保留。'
    if 键=='modifier-required':
        return '请同时按下 Command、Ctrl 或 Alt 修饰键。'
    if 键=='too-many-keys':
        return '最多同时按下两个非修饰键。请松开后重试。'
    if 键=='unsupported-browser':
        return '此浏览器暂不支持该组合。'
    #冲突句把占用者嵌进去。对不上的种类原样返回
    if 键=='conflict':
        return '已被「'+str(命令们 or '')+'」占用'
    if 键=='saved':
        return '已修改'
    if 键=='reset-failed':
        return '恢复默认失败。原快捷键已保留，请重试。'
    if 键=='review':
        return '已核对最新配置'
    if 键=='stale':
        return '快捷键配置或可用命令已更新。请核对最新键位后再保存。'
    if 键=='write-failed':
        return '保存失败。原快捷键和当前草稿已保留，请重试。'
    if 键=='not-ready':
        return '快捷键尚未准备好，请稍后重试。'
    if 键=='read':
        return '无法读取 '+str(位置 or '')+'。请检查访问权限后'+str(重载 or '')+'。'
    if 键=='invalid':
        return str(位置 or '')+' 的快捷键配置内容损坏。请先备份并修复该配置，然后'+str(重载 or '')+'。'
    if 键=='future':
        return str(位置 or '')+' 的快捷键配置由更新版本创建。请升级 Harness 后重试。'
    if 键=='native-failed':
        return '无法启用桌面录键保护，请关闭后重试。'
    return 键

def 快捷键读取失败(配置:dict,运行时:object)->str:
    '标明读不到的偏好、恢复办法，以及现在还在用的键位'
    if 运行时=='desktop':
        位置='userData/keybindings.json'
        重载='重新启动 Harness'
    else:
        位置='当前网站本地存储中的 dsh.keybindings.v1'
        重载='刷新页面'
    错误键=配置['error'] if 配置['error'] is not None else 'read'
    if 配置['usingDefaults']:
        使用句='当前使用默认键位。'
    else:
        使用句='当前继续使用上次读取成功的键位。'
    return 套用(错误键,位置,重载)+' '+使用句

def 快捷键失败(结果:dict,目录:object,运行时:object)->object:
    '描述没写成的偏好。命令名留在句子里'
    if 结果['status']=='unreadable':
        return 快捷键读取失败(结果['snapshot'],运行时)
    议题=结果['issue'] if 'issue' in 结果 else None
    if 议题:
        return 套用(议题)
    if 结果['status']=='conflict':
        冲突=结果.get('conflicts') or []
        名表=[]
        for 标识 in 冲突:
            名=标识
            for 项 in 目录:
                if 项['id']==标识:
                    名=项['label']
                    break
            名表.append(名)
        return '已被「'+', '.join(名表)+'」占用'
    return 套用(结果['status'])
