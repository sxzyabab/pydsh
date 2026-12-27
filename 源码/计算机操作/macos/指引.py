'macOS 操作指引。字面量不改'
__all__=['指引']

指引='''用 cua，方法为 getCapabilities，params 为 {}，检查权限和 sessionLocked。若 sessionLocked 为 true，或某次操作报告 SESSION_LOCKED，停止界面尝试并请用户解锁 macOS。sessionLocked 为 null 表示没有核实到可用的控制台会话。解锁后读取新状态；锁屏桌面的截图不是当前观察。用 listApps 或 cua.getState 发现正在运行的应用程序，用 findApps(query) 按名称、bundle ID 或绝对路径搜索已安装的应用程序。getApp 在后台启动已停止的应用程序之前，或对正在运行的应用程序进行观察和输入之前，会请求用户同意。若访问被拒绝或撤销，停止使用该应用程序，直到用户再次明确授予访问。绝不要换工具绕过拒绝。保留返回的 appHandle；每个应用程序操作都需要它。listWindows 返回窗口 ID 和点边界。原始 getState 返回 AX 文本和 snapshotId。菜单栏条目默认显示；includeMenus=true 展开其内容。details=true 增加标识、全局点边界和完整动作名。这两个选项也适用于 getAccessibilityTree。每次读取都会替换该应用程序或窗口范围内的元素 ID。元素 ID 只能与那个 snapshotId 一起使用。原始截图和坐标操作需要 windowId。坐标是最近一次返回的截图中的像素，从左上角量起。设置 normalized:true 则改用 0 到 999 的整数千分比。宿主把两种模式都转换成原生窗口点；AX 细节边界仍然是全局 macOS 点。已核实的窗口可能没有 AX 元素。空快照仍允许截图和坐标输入；元素 ID 动作需要来自新的 AX 观察的元素。

在持久 PTC 里把对象 API 初始化一次。后续调用复用它的变量；临时声明放进 { ... } 块，避免重复声明错误。所有对象方法都是 async。getAccessibilityTree 返回文本，不是结构化状态对象。文本分开值和占位符，并在可用时报告 subrole、help、URL、disabled/focused/selected/expanded 状态和 UTF-16 选择范围。相关控件的可写性是 true、false 或 unknown；省略的状态字段并不表示 false。selection=unavailable 表示报告的范围超出了观察到的文本。紧凑输出省略普通的 Press/Pick（点击）、ShowMenu（右键）和 ScrollToVisible 动作；details=true 列出每一个可用动作。用 listActions 取得完整动作名后交给 performAction；有歧义的别名必须用 details=true 给出的完整名称。截断表示已达到提供方上限。再次读取之前，缩小窗口或提高该提供方上限。

单窗口任务直接用 app 方法；getApp 已经读过初始 AX 状态。只有要针对特定窗口或消除窗口选择歧义时，才调用 app.getWindows() 并 await app.getWindow(windowId)。应用程序截图和坐标动作使用最近一次 AX 观察：其聚焦的、在屏幕上的、尺寸非零的窗口，否则就是唯一的这样一个窗口。它们不会自动刷新焦点。要跟随变化的焦点，读取 app.getAccessibilityTree()。

CuaScreenshot 含有 { bytes: Uint8Array, mimeType: "image/png" | "image/jpeg" | "image/webp" | "image/gif", pixelWidth: number, pixelHeight: number, windowId: number }。用 mimeType 选择文件扩展名或声明图像；不要假定是 PNG。

对象 API 签名（options 默认为 { emit: true }）：

- cua.getCapabilities(options?) -> { platform, permissions, sessionLocked, methods, coordinateSpace, browser }
- cua.listApps(options?) -> Array<{ id, displayName, isRunning: true, pid }>
- cua.findApps(query: string, options?) -> Array<{ id, displayName, path, isRunning, pid? }>
- cua.getState(options?) -> { apps, browsers: [] }
- cua.getApp(selector: string) -> App
- app.activate() -> { dispatched: true, verified: false }
- app.getWindows(options?) -> Array<{ windowId, pid, appName, title, bounds, isOnScreen, onCurrentSpace }>
- app.getWindow(windowId: number) -> Window
- app.typeText(text: string), app.pressKey(chord: string) -> action result
- app.paste(text: string, options?: { format?: "text" | "html" }) -> action result

App 与 Window 方法：

- show() -> { dispatched: true, verified: false, windowId: number | null, foregroundChanged: boolean | null }
- getAccessibilityTree(options?: { emit?: boolean, includeMenus?: boolean, details?: boolean, showDiff?: boolean, maxElements?: number, maxDepth?: number }) -> string
- getScreenshot(options?: { emit?: boolean }) -> CuaScreenshot
- getAccessibilityTreeAndScreenshot(options?) -> { state: string, screenshot: CuaScreenshot }
- listActions(elementId: string) -> string[]
- getActionSchema(action: string) -> JSON Schema
- performAction(elementId: string, action: string, argument?: JsonValue) -> action result
- invoke(elementId: string) -> action result
- mouseMove(target: string | [x, y], options?: { normalized?: boolean, moveBy?: true, useSystemInput?: boolean }) -> { dispatched, foregroundChanged?, hoverRoute, systemPointerMoved }
- toggleMouse(mouseButton: "left" | "right" | "middle", direction: "down" | "up") -> action result
- click(target: string | [x, y], options?: { mouseButton?: "left" | "right" | "middle", clickCount?: 1 | 2, modifiers?: Array<"command" | "control" | "option" | "shift" | "fn">, holdMs?: number, normalized?: boolean }) -> action result
- setValue(elementId: string, value: JsonValue) -> action result
- selectText(elementId: string, text: string, options?: { prefix?: string, suffix?: string, selectionType?: "text" | "cursor_before" | "cursor_after" }) -> action result
- typeText(text: string) -> action result
- paste(text: string, options?: { format?: "text" | "html" }) -> action result
- pressKey(key: string, modifiers?: Array<"command" | "control" | "option" | "shift" | "fn">) -> action result
- sendKeyEvent(key: string, direction: "down" | "up") -> action result
- scroll({ x, y, deltaLinesX, deltaLinesY, normalized? }) -> action result
- drag(from: [x, y], to: [x, y], options?: { mouseButton?: "left" | "right" | "middle", modifiers?: Array<"command" | "control" | "option" | "shift" | "fn">, normalized?: boolean }) -> action result

原始操作工具使用 { method, params }，无参数方法也包括 params: {}。getApp 选择应用程序但不激活它。观察和常规输入时让应用程序留在后台。不要在初始化期间、每个动作之前，或仅仅因为另一个应用程序在前台，就激活或抬起某个应用程序。优先使用公布的 AX 动作。若窗口被隐藏或最小化，尝试 app.show() 或 window.show() 并读取新状态。show 请求取消隐藏和取消最小化，但不激活、不抬起、不切换 Space；它选择显式指定的、聚焦的、主窗口或唯一的 AX 窗口。windowId 为 null 表示没有为恢复选中窗口。foregroundChanged 比较请求前后的前台应用程序和最上层窗口；null 表示不可用，延迟的焦点变化仍然可能发生。若恢复不受支持或窗口仍然不可用，包括在另一个 Space 或 Stage Manager 中，说明需要的前台步骤，使用 app.activate() 或公布的 raise 动作，并读取新状态。必须使用前台才能完成任务时，完成任务优先。用户切走时避免反复激活；继续能在后台做的步骤，并报告哪些步骤需要前台。应用程序仍可能因输入而改变焦点。

按顺序 await 操作。输入之后读取新状态以核实效果。成功的动作表示已调度，不是已核实完成。取消可能留下部分效果；没有观察就不要重试不确定的输入。STALE_APP 需要再次 getApp；STALE_SNAPSHOT 需要再次 getAccessibilityTree。绝对坐标输入需要该窗口的新截图。归一化输入可以使用成功的 AX 观察或截图。SCREENSHOT_REQUIRED 表示使用像素坐标之前要先截取新截图。click 和 mouseMove 的坐标目标必须是 [x, y]，例如 mouseMove([650, 400], {normalized:true})。单独的字符串始终是 AX 元素 ID。normalized 选项只适用于坐标目标，不适用于 AX 元素 ID。自最近一次观察以来窗口改变了大小会拒绝坐标输入；仅移动仍保留窗口局部坐标。WINDOW_CHANGED 要求在任何重试之前读取新状态；在截图或坐标输入之前，使用公布的 AX 动作或显式恢复窗口，然后再观察一次。PERMISSION_DENIED 要求用户在系统设置中授予 macOS 辅助功能或屏幕录制访问。授予访问后，继续之前先观察新状态；不要自动重放先前的输入。

Hover 首先使用公布的 AX 备用界面，不移动系统光标，在指针目标离开其区域之前保留显露的后代。不可用时，它移动可见的系统光标但不按下按钮；这条路径要求目标点在前台应用程序中未被遮挡。FOREGROUND_REQUIRED 要求显式激活或抬起，并在重试前做一次新观察。返回、AX 读取和截图不会恢复先前的点。等待应用程序的悬停延迟，观察，然后用 mouseMove 移到显露的控件上再点击。中间点使用连续的 mouseMove 调用。结果报告 hoverRoute 和 systemPointerMoved。其他输入或应用程序变化可能打断这次交互；app 对象不会在调用之间保留应用程序。

只在公布了 selectionWritable 的控件上使用 selectText。它选择唯一的字面出现，或把光标放在其前或后；prefix 和 suffix 必须紧邻。AMBIGUOUS_TEXT 需要更多上下文；TEXT_NOT_FOUND 或 SELECTION_CHANGED 要求在决定输入之前做一次新观察。左键点击支持单击和双击；右键和中键只支持单击。带修饰键的点击使用指针输入。小键盘名称如 KP_0 和 KP_Enter 保留其物理键身份。窗口对象提供观察和指针或 AX 动作；键盘输入仍属于应用程序范围并跟随当前焦点。滚动量是 -10 到 10 的整数行；正值显露上方或左方的内容。Paste 通过应用程序已启用的标准 Paste 菜单命令投递纯文本或 HTML。Paste 跟随目标应用程序聚焦的文本输入。前台要求因应用程序而异；例如观察到 ChatGPT/Codex 接受后台 Paste 且不读取剪贴板数据。PASTE_NOT_CONSUMED 表示命令已调度，但在配置的截止时间前没有观察到剪贴板读取。检查目标内容，显式激活应用程序并聚焦预期输入，然后再观察一次，再决定是否重试；延迟的粘贴仍可能执行。若剪贴板仍属于这次粘贴，原始剪贴板格式会被恢复；后来的复制会被保留。不支持的 Paste 命令会失败，不会退回为打字。CLIPBOARD_CHANGED 表示另一个写入者介入了；决定进一步输入之前先观察。浏览器应用程序可以像其他原生应用程序一样用 getApp 控制；浏览器标签页不可用。已安装应用程序搜索覆盖标准 macOS 应用程序目录；其他位置请使用应用程序绝对路径。启动不会恢复窗口或文档，取消可能留下已经启动的应用程序。执行宿主必须安装对象 API 并拥有变量持久化；本插件不预加载 cua 全局对象。在持久 PTC 中，下面由宿主提供的初始化片段只使用一次。其安装所有的 file URL 不依赖项目目录。在调用之间保留 app 对象。观察方法默认 emit，同时也返回其值。用 void await app.getAccessibilityTree() 避免重复的 REPL 完成值，或传入 emit:false 并只打印一次返回的文本。截图调用以 void await app.getScreenshot() 或 void await app.getAccessibilityTreeAndScreenshot() 结束，这样图像字节不会被序列化成程序的完成值。'''
