'定位与交互的共享原语：指针宽限、点外关闭、无轮廓聚焦、输入模态与键盘合成'
from threading import Lock as 锁
from weakref import WeakKeyDictionary as 弱键字典
from weakref import WeakKeyDictionary as 弱引用键字典
from ..异常 import 基础界面错误

__all__=[
    '指针宽限毫秒',
    '指针宽限',
    '点外关闭',
    '无轮廓聚焦',
    '指针输入值',
    '键盘输入值',
    '输入模态属性',
    '指针模态',
    '挂上输入模态',
    '观察合成',
]

指针宽限毫秒=200

class 指针宽限:
    '安排关闭，或取消还没到点的一次'

    def __init__(自身,关闭,页面):
        '记下关闭回调和这一页。计时落在传入的页面上'
        if 页面 is None:
            raise 基础界面错误('指针宽限没有页面')
        自身.关闭=关闭
        自身.页面=页面
        自身.定时=None

    def 安排关闭(自身):
        '替换未触发的一次'
        自身.取消()
        def 到期():
            '宽限到点，执行最新关闭'
            自身.定时=None
            if 自身.关闭 is not None:
                自身.关闭()
        自身.定时=自身.页面.setTimeout(到期,指针宽限毫秒)

    def 取消(自身):
        '清待关闭'
        if 自身.定时 is not None:
            自身.页面.clearTimeout(自身.定时)
            自身.定时=None



def 点外关闭(根,打开,置关,传送=None):
    '表面开着时，点在根和传送层外面就调用置关(False)。返回拆除函数'
    if not 打开 or 根 is None:
        return lambda: None
    文档=根.ownerDocument
    def 在内(盒,目标):
        '盒存在且包住目标'
        if 盒 is None:
            return False
        return 盒.contains(目标)

    def 关闭(事件):
        '根和传送层都不包含目标时关掉'
        目标=事件.target
        if 在内(根,目标):
            return
        if 在内(传送,目标):
            return
        置关(False)
    文档.addEventListener('pointerdown',关闭)
    def 拆除():
        '卸掉这次的 pointerdown'
        文档.removeEventListener('pointerdown',关闭)
    return 拆除

释放表=弱键字典()#元素 → 解除自动焦点标记
导航键=frozenset(('Tab','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Home','End'))#会恢复轮廓的导航键

def 无轮廓聚焦(元素,选项=None):
    '聚焦自动目标，键盘导航或 blur 前不显示焦点轮廓。元素为接收自动焦点的控件或容器；选项为浏览器 focus 选项'
    旧=释放表.get(元素)
    if 旧 is not None:
        旧()
    def 释放(事件=None):
        '解除标记并拆监听。作为 blur 监听器被调用时会收到事件，忽略'
        元素.removeAttribute('data-dsh-automatic-focus')
        元素.removeEventListener('blur',释放)
        元素.removeEventListener('keydown',导航,True)
        释放表.pop(元素,None)
    def 导航(事件):
        '真导航键则恢复轮廓；合成与修饰键不算'
        if (not getattr(事件,'isComposing',False)
            and not getattr(事件,'ctrlKey',False)
            and not getattr(事件,'altKey',False)
            and not getattr(事件,'metaKey',False)
            and getattr(事件,'key',None) in 导航键):
            释放()
    释放表[元素]=释放
    元素.setAttribute('data-dsh-automatic-focus','')
    元素.addEventListener('blur',释放)
    元素.addEventListener('keydown',导航,True)
    if 选项 is None:
        元素.focus()
    else:
        元素.focus(选项)
    匹配=getattr(元素,'matches',None)#页面元素才有
    if 匹配 != None and not 匹配(':focus'):
        释放()


指针输入值='pointer'
键盘输入值='keyboard'
输入模态属性='data-input-modality'#写在这一页的 documentElement 上

焦点导航=frozenset(('Tab','Home','End','PageUp','PageDown'))#方向键另用 startsWith Arrow
_页面状态=弱引用键字典()#页面到这一页的输入模态，页面退场后自动丢掉
_状态锁=锁()#每一页从各自的线程挂上来


class 输入模态:
    '一页的输入模态。指针归属、焦点环归属与按下的键来自哪里都记在这里'
    def __init__(自身,页面):
        '这一页还没有任何输入'
        自身.页面=页面
        自身.指针=False#上次输入是否来自指针（给工具提示）
        自身.占焦=False#焦点环是否仍按指针态隐藏
        自身.按键源=None#keydown 时的真实目标

    def 发布(自身):
        '把当前焦点环归属写到这一页的 documentElement'
        根=自身.页面.document.documentElement
        值=指针输入值 if 自身.占焦 else 键盘输入值
        根.setAttribute(输入模态属性,值)


def 指针模态(页面):
    '这一页上次输入是否来自指针，与焦点环是否显示无关'
    if 页面 == None:
        return False
    with _状态锁:
        状态=_页面状态.get(页面)
    if 状态 == None:
        return False
    return 状态.指针


def 挂上输入模态(页面):
    '在这一页上听指针、按键和焦点。调用方在页面挂载时传入真实页面，返回拆除函数'
    if 页面 == None:
        raise 基础界面错误('输入模态没有页面')
    状态=输入模态(页面)
    with _状态锁:
        _页面状态[页面]=状态

    def 指针按下(_事件=None):
        '指针按下：指针拥有输入与焦点环'
        状态.指针=True
        状态.占焦=True
        状态.按键源=None
        状态.发布()

    def 按键(事件):
        '按键：工具提示切键盘；导航键才亮环'
        状态.指针=False
        if getattr(事件,'isComposing',False):
            状态.按键源=None
            return
        取路径=getattr(事件,'composedPath',None)
        if 取路径 != None:
            链=取路径()
            状态.按键源=链[0] if len(链)>0 else getattr(事件,'target',None)
        else:
            状态.按键源=getattr(事件,'target',None)
        键=getattr(事件,'key',None)
        if 键 not in 焦点导航 and not (isinstance(键,str) and 键.startswith('Arrow')):
            return
        状态.占焦=False
        状态.发布()

    def 焦点入(事件):
        '按键后焦点落到别的控件 → 亮环'
        if 状态.按键源 is None:
            return
        取路径=getattr(事件,'composedPath',None)
        if 取路径 != None:
            链=取路径()
            当前=链[0] if len(链)>0 else getattr(事件,'target',None)
        else:
            当前=getattr(事件,'target',None)
        if 当前 is 状态.按键源:
            return
        状态.按键源=None
        if not 状态.占焦:
            return
        状态.占焦=False
        状态.发布()

    def 失焦(_事件=None):
        '窗口失焦清按键源'
        状态.按键源=None

    页面.addEventListener('pointerdown',指针按下,True)
    页面.addEventListener('keydown',按键,True)
    页面.addEventListener('focusin',焦点入,True)
    页面.addEventListener('blur',失焦)

    def 拆除():
        '卸下这一页的输入模态监听'
        页面.removeEventListener('pointerdown',指针按下,True)
        页面.removeEventListener('keydown',按键,True)
        页面.removeEventListener('focusin',焦点入,True)
        页面.removeEventListener('blur',失焦)
        with _状态锁:
            if 页面 in _页面状态:
                del _页面状态[页面]
    return 拆除

def 观察合成(文档):
    '观察合成直至关闭键释放或被消费。文档为其输入事件归属调用方的文档。返回含 guards / dispose 的守卫对象'
    组合中=False#compositionstart～end 之间
    刚结束=False#刚 compositionend，等关闭键或 keyup
    def 开始(事件=None):
        '进入合成'
        nonlocal 组合中
        组合中=True
    def 结束(事件=None):
        '结束合成，并开始拦住紧跟着的那一记键'
        nonlocal 组合中,刚结束
        组合中=False
        刚结束=True
    def 释放(事件=None):
        'keyup 后关闭键窗口结束'
        nonlocal 刚结束
        刚结束=False
    def 失焦(事件=None):
        '窗口失焦时两端状态一并清掉'
        nonlocal 组合中,刚结束
        组合中=False
        刚结束=False
    文档.addEventListener('compositionstart',开始,True)
    文档.addEventListener('compositionend',结束,True)
    文档.addEventListener('keyup',释放,True)
    视口=getattr(文档,'defaultView',None)#窗口
    if 视口 is not None:
        视口.addEventListener('blur',失焦)
    def 守卫(事件):
        '当前键是否仍属合成或刚结束的关闭键；读后清一次性刚结束'
        nonlocal 刚结束
        键码=getattr(事件,'keyCode',None)#旧键码 IME 229
        挡住=组合中 or 刚结束 or getattr(事件,'isComposing',False) or 键码==229
        刚结束=False
        return 挡住
    def 拆除():
        '卸全部监听'
        文档.removeEventListener('compositionstart',开始,True)
        文档.removeEventListener('compositionend',结束,True)
        文档.removeEventListener('keyup',释放,True)
        if 视口 is not None:
            视口.removeEventListener('blur',失焦)
    return {'guards':守卫,'dispose':拆除}
