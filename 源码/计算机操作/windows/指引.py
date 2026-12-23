'Windows 操作说明。字面量不改'
from __future__ import annotations
__all__=['指引']

平台说明='Windows：辅助功能树操作只在窗口级别可用。模拟的鼠标和键盘输入还不完整，暂时不要使用。窗口截图仍然可用。'

方法说明={
    'cua.getApp':'Windows 接受 listApps 返回的精确 AUMID，或已有的绝对 .exe 路径，包括不在 listApps 里的可执行文件。显示名和 PID 不是替代选择器。选择沿用现有的应用程序同意流程，仅在应用程序未运行时启动它。',
    'cua.findApps':'Windows 上未实现。用 listApps 发现应用程序，或把已知的绝对 .exe 路径传给 getApp。',
    'getAccessibilityTree':'为一次读取设置节点数或深度。Windows 接受的 maxElements 为 1 到 100000，maxDepth 为 1 到 512。省略的上限使用提供方设置；maxDepth=1 只包含窗口根。若树被截断，选择更窄的窗口或提高相应上限。includeMenus 展开菜单内容。元素 ID 是 UI Automation 的 RuntimeId，格式为斜杠分隔的整数字符串，例如 "12/345/6"。把完整字符串原样作为 elementId 传入。每个元素列出它支持的全部 pattern，不是动作名。Disabled 是观察到的状态，不是禁止尝试该操作。',
    'listActions':'动作使用区分大小写的 Pattern.Action 名称，例如 "Invoke.Invoke"、"Toggle.Toggle" 和 "ExpandCollapse.Expand"。每个 pattern 有一组已知的原生 UI Automation 操作。一个 pattern 可以暴露多个动作。直接使用已公布 pattern 的已知操作；需要确认暴露的操作时调用 listActions。查询方法不通过 performAction 暴露。',
    'invoke':'提供方为已知 pattern 选择默认动作。失败的操作不会改用另一个 pattern 或模拟输入来重试。',
    'performAction':'使用精确的 Pattern.Action 名称。无参数操作省略 argument 或传入 null。单个参数作为其直接 JSON 值传入；多个参数作为对象传入，键使用它们的原生名称。枚举值使用精确名称字符串。示例：await win.performAction(id, "Value.SetValue", "hello"); await win.performAction(id, "Window.SetWindowVisualState", "Normal"); await win.performAction(id, "Transform.Resize", { width: 800, height: 600 })。',
}

def 拼说明()->str:
    '平台限制在前，各方法的 Windows 细节跟在后面'
    段=[平台说明,'']
    for 方法,说明 in 方法说明.items():
        段.append(方法+' '+说明)
    return '\n'.join(段)

指引=拼说明()
