'以 `$PYDSH_HOME/.credentials.yaml` 为文件后端的凭证提供方，按各层受信任程度叠在环境之上'
import os
from dataclasses import dataclass as 数据类
from threading import RLock as 可重入锁类
from ...依赖.cordis import 服务
from ...模型后端.llm import 不变量错误
from ...依赖.schemastery import 字符串字段,布尔字段,数字字段
from ..凭据 import 凭证提供方,凭证引用,解析凭证键,记录描述,记录地址
from ...工具.原子写入 import 原子写文件,带文件锁
from ...工具.主目录路径 import 规范化监视路径,解析主目录
from ...工具.启动环境 import 取启动环境
from .文档 import (
    凭证文件名,文档版本,解析凭证文档,渲染扁平迁移,渲染引用,渲染记录,
    断言仅所有者,是否缺席,读取文档文本,同json值,断言可存api密钥,断言json值,
)
from .监视 import 监视,监视选项
from .异常 import 本地凭据错误

__all__=[#仅中文公开名；Cordis 槽英文别名不入表
    '配置模式','解析规格','本地凭证提供方','默认','本地凭据错误',
]

_未写=object()#可选键没写时的标记，成字典时不带这个键

@数据类(frozen=True)
class 运行规格:
    '插件配置落到运行时的三样。文件名已是绝对路径'
    文件名:str
    监视:bool
    防抖毫秒:int

    def 成字典(自身):
        '按 filename、watch、debounceMs 组回'
        return {'filename':自身.文件名,'watch':自身.监视,'debounceMs':自身.防抖毫秒}

@数据类(frozen=True)
class 解析命中:
    '一条引用解析到的值和来源。交给调用方时再组回原键'
    解析值:str
    来源:str

    def 成字典(自身):
        '调用方按 value、source 读'
        return {'value':自身.解析值,'source':自身.来源}

@数据类(frozen=True)
class 引用描述:
    '一条引用的配置面。未配置时不写 source'
    已配置:bool
    可写:bool
    来源:object=_未写

    def 成字典(自身):
        '配置面按 configured、writable、source 读'
        结果={'configured':自身.已配置,'writable':自身.可写}
        if 自身.来源 is not _未写:
            结果['source']=自身.来源
        return 结果

配置模式={
    'path':字符串字段(),
    'dshHome':字符串字段(),
    'watch':布尔字段(默认值=True),
    'debounceMs':数字字段(最小=0,默认值=100),
}

def 解析规格(配置):
    """从插件配置解析运行时规格：显式 `path` 胜出，否则文档位于 harness 主目录下的 `.credentials.yaml`。
    默认值在这里给出，绝不内联。"""
    路径=配置['path'] if 配置 is not None and 'path' in 配置 else None
    主目录=配置['dshHome'] if 配置 is not None and 'dshHome' in 配置 else None
    监视开关=配置['watch'] if 配置 is not None and 'watch' in 配置 else None
    防抖毫秒=配置['debounceMs'] if 配置 is not None and 'debounceMs' in 配置 else None
    if 监视开关 is None:
        监视开关=True
    if 防抖毫秒 is None:
        防抖毫秒=100
    if 路径 is None:
        文件名=os.path.abspath(os.path.join(解析主目录(主目录),凭证文件名))
    else:
        文件名=os.path.abspath(路径)
    return 运行规格(文件名,监视开关,防抖毫秒)

class 本地凭证提供方(凭证提供方):
    '以 `$PYDSH_HOME/.credentials.yaml` 为文件后端'
    Config=配置模式
    def __init__(自身,ctx,配置):
        """用上下文与配置构造本地提供方。
        编程式构造可能绕过 Schemastery 归一化；无论哪条路径都在这一步显式解析同一套默认值"""
        super().__init__(ctx)
        自身.配置=配置
        自身.规格=解析规格(配置)
        #内容等于这份缓存的监视事件是空操作，用来抑制自己的写入
        自身.文本=None
        自身.值表={}
        自身.记录表={}
        #重载和行编辑一次一个；重入排到当前操作后面，避免读到写到一半的文本
        自身._操作锁=可重入锁类()
        自身._深度=0
        自身._随后=[]
        自身.已关闭=False
        自身.__dict__[服务.初始化]=自身._初始化

    def 是否已关闭(自身):
        '`已关闭` 的不透明读取：控制流无法把它收窄过等待点'
        return 自身.已关闭

    def _初始化(自身):
        '登记拆除排水，启动时读盘，可选地监视外部编辑'
        def 排水():
            '排水：拒绝新操作，再结算已排队的，只有存储静止后拆除才完成'
            自身.已关闭=True
        yield 排水
        自身.启动读取()
        if not 自身.规格.监视:
            return
        稳定=自身.规格.防抖毫秒
        监视器=监视(规范化监视路径(自身.规格.文件名),监视选项(稳定,max(1,min(稳定,10))))#轮询间隔夹在 1 与窗口之间且不超过 10
        def 收到全部(*位置参数):
            '任意文件系统事件'
            if 自身.已关闭:
                return
            自身.排队刷新()
        def 收到就绪(*位置参数):
            '监视器就绪时再读一次，补上启动竞态漏掉的写入。'
            if 自身.已关闭:
                return
            自身.排队刷新()
        def 收到错误(错误):
            '监视出错'
            自身.ctx.日志.警告('本地凭据：监视凭证文档失败')#不写路径
            自身.ctx.日志.警告(错误)
        监视器.on('all',收到全部)
        监视器.on('ready',收到就绪)
        监视器.on('error',收到错误)
        def 拆除监视():
            '静止：停止接事件，关闭监视器，再等掉已排队或飞行中的操作，使拆除后不再发布'
            自身.已关闭=True
            监视器.close()
        yield 拆除监视

    def 继承值(自身,引用):
        '一条引用的继承环境值；空或未设置时为 None'
        条目=取启动环境(自身.ctx).从中取(引用,['process'])
        if 条目 is None:
            return None
        值=条目['value']
        if 值 is not None and len(值)>0:
            return 值
        return None

    def dotenv回退(自身,引用):
        """一条引用的 `.env` 回退——在托管存储之下，从不在其上。
        启动项目高于用户主目录文件，与环境分层一致：更具体的位置胜出"""
        条目=取启动环境(自身.ctx).从中取(引用,['project-env','user-env'])
        if 条目 is None:
            return None
        值=条目['value']
        if 值 is not None and len(值)>0:
            return 条目
        return None

    def 解析(自身,引用):
        """按层解析引用。
        继承环境胜出，然后托管文件，最后 dotenv 回退"""
        继承=自身.继承值(引用)
        if 继承 is not None:
            return 解析命中(继承,'env').成字典()
        文件层值=自身.值表[引用] if 引用 in 自身.值表 else None
        if 文件层值 is not None:
            return 解析命中(文件层值,'file').成字典()
        回退=自身.dotenv回退(引用)
        if 回退 is not None:
            return 解析命中(回退['value'],回退['source']).成字典()
        return None

    def 描述(自身,引用):
        """描述引用而不给值。
        只有继承环境不可写：那是本进程无法编辑的一层。
        用户 `.env` 值在要紧的意义上可写——存一个键就会把它替换成生效的那一个"""
        if 自身.继承值(引用) is not None:
            return 引用描述(True,False,'env').成字典()
        文件层值=自身.值表[引用] if 引用 in 自身.值表 else None
        if 文件层值 is not None:
            return 引用描述(True,True,'file').成字典()
        回退=自身.dotenv回退(引用)
        if 回退 is not None:
            return 引用描述(True,True,回退['source']).成字典()
        return 引用描述(False,True).成字典()

    def 设置(自身,引用,存入文本):
        """写入可写源。
        空值不得存，改用移除"""
        if len(存入文本)==0:
            raise 本地凭据错误(f'凭证引用 "{引用}" 不能存空值，请改用移除')
        自身.写入(引用,存入文本)

    def 移除(自身,引用):
        '删除可写源条目'
        自身.写入(引用,None)

    def 读取记录(自身,凭证键):
        '读一条已存记录；未存时为 None'
        return 自身.记录表[凭证键] if 凭证键 in 自身.记录表 else None

    def 描述记录(自身,凭证键):
        '为配置面描述一条记录，不暴露其值'
        现存记录=自身.读取记录(凭证键)
        if 现存记录 is None:
            return 记录描述(False,True).成字典()
        return 记录描述(True,True,现存记录['kind']).成字典()

    def 列举记录(自身):
        '枚举每条已存记录的地址与标签'
        return [记录地址(解析凭证键(键),记录['kind']).成字典() for 键,记录 in 自身.记录表.items()]

    def 修改记录(自身,凭证键,变更):
        '对一条记录的读-改-写，持久进 versioned records 节'
        if 自身.是否已关闭():
            raise 本地凭据错误(f'本地凭据已拆除，不能修改 "{凭证键}"')
        def 操作():
            '真正修改排进互斥链'
            if 自身.是否已关闭():
                raise 本地凭据错误(f'排队的修改 "{凭证键}" 执行前，本地凭据已拆除')
            os.makedirs(os.path.dirname(自身.规格.文件名),exist_ok=True,mode=0o700)
            def 持锁():
                '持锁读改写'
                自身.从盘面对账()
                当前=自身.记录表.get(凭证键)
                下一份=变更(当前)
                if 下一份 is None:
                    return 当前
                if 下一份['kind']=='grant':
                    断言json值(f'凭证记录 "{凭证键}" 的 payload',下一份['payload'],set())
                else:
                    断言可存api密钥(凭证键,下一份)
                下一文本=渲染记录(自身.文本,凭证键,下一份)
                原子写文件(自身.规格.文件名,下一文本,{'mode':0o600,'dirMode':0o700})
                自身.文本=下一文本
                自身.记录表[凭证键]=下一份
                自身.通知记录已更新(凭证键)
                return 下一份
            return 带文件锁(自身.规格.文件名,持锁)
        return 自身.入队(操作)

    def 删除记录(自身,凭证键):
        '移除一条记录；本就不存在则为空操作'
        if 自身.是否已关闭():
            raise 本地凭据错误(f'本地凭据已拆除，不能删除 "{凭证键}"')
        def 操作():
            '真正删除排进互斥链'
            if 自身.是否已关闭():
                raise 本地凭据错误(f'排队的删除 "{凭证键}" 执行前，本地凭据已拆除')
            os.makedirs(os.path.dirname(自身.规格.文件名),exist_ok=True,mode=0o700)
            def 持锁():
                '持锁删除'
                自身.从盘面对账()
                if 凭证键 not in 自身.记录表:
                    return None
                下一文本=渲染记录(自身.文本,凭证键,None)
                原子写文件(自身.规格.文件名,下一文本,{'mode':0o600,'dirMode':0o700})
                自身.文本=下一文本
                自身.记录表.pop(凭证键,None)
                自身.通知记录已更新(凭证键)
                return None
            带文件锁(自身.规格.文件名,持锁)
            return None
        return 自身.入队(操作)

    def 入队(自身,操作):
        '跑一次互斥文档操作。正在跑时，重入排到当前这条后面，当前调用不等那条的结果'
        def 跑随后():
            '按排入顺序跑完重入操作。某一条失败只记日志，后面的继续'
            while 自身._随后:
                下一项=自身._随后.pop(0)
                try:
                    下一项()
                except Exception as 错误:
                    自身.ctx.日志.错误('本地凭据：排队操作失败')#不写路径
                    自身.ctx.日志.错误(错误)
        if 自身._深度>0:
            自身._随后.append(操作)
            return None
        自身._操作锁.acquire()
        自身._深度=1
        try:
            try:
                结果=操作()
            except Exception:
                跑随后()
                raise
            跑随后()
            return 结果
        finally:
            自身._深度=0
            自身._操作锁.release()

    def 排队刷新(自身):
        '排一次重载。失败记成错误，后面的操作继续'
        def 刷新并捕获():
            '重载失败不得静默停热重载'
            try:
                自身.刷新()
            except Exception as 错误:#刷新可抛文档解析与不变量错误，无法再收窄
                自身.ctx.日志.错误('本地凭据：重新载入提交失败')#不写路径
                自身.ctx.日志.错误(错误)
        自身.入队(刷新并捕获)

    def 写入(自身,引用,存入文本):
        '排队一次行编辑；入口检查尽早拒绝，队列在运行时再判定一次'
        动词='unset' if 存入文本 is None else 'set'
        if 自身.是否已关闭():
            raise 本地凭据错误(f'本地凭据已拆除，不能{动词} "{引用}"')
        自身.断言未被遮蔽(引用,动词)
        def 操作():
            '真正写入排进互斥链'
            if 自身.是否已关闭():
                raise 本地凭据错误(f'排队的 {动词} "{引用}" 执行前，本地凭据已拆除')
            自身.断言未被遮蔽(引用,动词)
            os.makedirs(os.path.dirname(自身.规格.文件名),exist_ok=True,mode=0o700)#写锁的独占创建需要父目录存在；0700，因为 harness 主目录装着用户私有数据
            def 持锁():
                '读改写：并入本进程尚未观察到的盘上状态——仍在监视器防抖窗口内的外部编辑、监视器漏掉的变更、或其他进程的写入——使下面的行编辑绝不能复活一份过期文档'
                自身.从盘面对账()
                现存引用值=自身.值表.get(引用)
                if 存入文本 is None and 现存引用值 is None:
                    return None
                下一文本=渲染引用(自身.文本,引用,存入文本)
                原子写文件(自身.规格.文件名,下一文本,{'mode':0o600,'dirMode':0o700})#0600：装着密钥的文档绝不能全局可读
                自身.文本=下一文本
                if 存入文本 is None:
                    自身.值表.pop(引用,None)
                else:
                    自身.值表[引用]=存入文本
                自身.通知已更新(引用)#提交之后：坏掉的观察者绝不能让这次持久写入看起来失败（INVARIANT 失败仍会重抛）
                return None
            带文件锁(自身.规格.文件名,持锁)
            return None
        return 自身.入队(操作)

    def 断言未被遮蔽(自身,引用,动词):
        """拒绝会被继承环境遮蔽成看似无效果的写入。
        只有那一层能遮蔽写入：本提供方解析的其余层都排在正在写的文档之下"""
        if 自身.继承值(引用) is not None:
            raise 本地凭据错误(f'凭证引用 "{引用}" 由启动环境只读提供，{动词} 不会生效。请在启动所用的环境里去掉它')

    def 启动读取(自身):
        """启动读取：缺席文件是空存储；无效文件让插件激活失败。
        识别的预发布扁平布局先就地升级"""
        断言仅所有者(自身.规格.文件名)
        try:
            文本=读取文档文本(自身.规格.文件名)
        except OSError as 错误:
            if not 是否缺席(错误):
                raise 错误
            return
        if 渲染扁平迁移(文本) is not None:
            文本=自身.迁移扁平文档()
        文档=解析凭证文档(文本)
        自身.值表=文档['refs']
        自身.记录表=文档['records']
        自身.文本=文本

    def 迁移扁平文档(自身):
        '识别的预发布扁平布局的一次性升级'
        def 持锁():
            '持锁迁移'
            当前=读取文档文本(自身.规格.文件名)
            迁移文本=渲染扁平迁移(当前)
            if 迁移文本 is None:
                return 当前
            原子写文件(自身.规格.文件名,迁移文本,{'mode':0o600,'dirMode':0o700})
            自身.ctx.日志.信息('本地凭据：已把凭证文档迁到版本 %d，值没有改',文档版本)#不写路径
            return 迁移文本
        return 带文件锁(自身.规格.文件名,持锁)

    def 刷新(自身):
        """监视事件后重读文档。
        未变内容（包括本提供方自己的写入）是空操作；不可读文档保留上一份好快照并警告——活着的热重载绝不能把进程打下来。
        逃出扇出的不变量违规不是重载失败，会传到队列的错误面"""
        try:
            自身.从盘面对账()
        except Exception as 错误:
            if isinstance(错误,不变量错误):
                raise 错误
            自身.ctx.日志.警告('本地凭据：重新载入失败，保留上一份可用文档')#不写路径
            自身.ctx.日志.警告(错误)

    def 从盘面对账(自身):
        """把盘上文本与缓存比较，把任何差异发布进能力缝。
        缺席发布空存储；不可读或无效文档抛出，好让各调用方自选策略——重载警告并保留上一份好快照，写入大声失败而不是覆盖一份它读不懂的文档"""
        # 每次重载和每次写入前再检查 mode：外部编辑器或还原的备份可能在启动后放宽权限；启动时检过一次不够。
        断言仅所有者(自身.规格.文件名)
        try:
            文本=读取文档文本(自身.规格.文件名)
        except OSError as 错误:
            if not 是否缺席(错误):
                raise 错误
            文本=None
        # 未变内容（包括本提供方自己的写入）是空操作——文本缓存自我写入抑制。
        if 文本==自身.文本:
            return
        下一={'refs':{},'records':{}} if 文本 is None else 解析凭证文档(文本)
        变更引用=自身.变更引用(自身.值表,下一['refs'])
        变更记录=自身.变更记录(自身.记录表,下一['records'])
        自身.文本=文本
        自身.值表=下一['refs']
        自身.记录表=下一['records']
        for 引用 in 变更引用:
            自身.通知已更新(引用)
        for 键 in 变更记录:
            自身.通知记录已更新(键)

    def 变更引用(自身,先前,下一):
        '存储值已变的条目；解析器已经证明每个键都可寻址'
        变更=[]
        见过的键=set()
        键列表=[]
        for 键 in list(先前.keys())+list(下一.keys()):
            if 键 in 见过的键:
                continue
            见过的键.add(键)
            键列表.append(键)
        for 键 in 键列表:
            if 先前.get(键)==下一.get(键):
                continue
            变更.append(凭证引用(键))
        return 变更

    def 变更记录(自身,先前,下一):
        '存储值已变的记录'
        变更=[]
        见过的键=set()
        for 键 in list(先前.keys())+list(下一.keys()):
            if 键 in 见过的键:
                continue
            见过的键.add(键)
            if 同json值(先前.get(键),下一.get(键)):
                continue
            变更.append(解析凭证键(键))
        return 变更

default=本地凭证提供方#Cordis 默认导出