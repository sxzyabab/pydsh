'文件系统服务：稳定目标身份、进程路径、file URI、包含关系、文本/字节读写与原子变更'
from ...依赖.cordis import 服务
from .异常 import (
    文件系统错误,路径不存在,不是目录,不是普通文件,不是文本,文件过大,
    权限不足,沙箱拒绝,读写失败,版本过期,尚未观察,编辑未找到,编辑不唯一,
    已中止,补丁不匹配,同一目标,已经存在,取失败码,按码取类型,
)
from .类型 import 目标键,版本令牌
__all__=[
    '目标键','版本令牌','文件系统','文件系统错误','路径不存在','不是目录','不是普通文件',
    '不是文本','文件过大','权限不足','沙箱拒绝','读写失败','版本过期','尚未观察',
    '编辑未找到','编辑不唯一','已中止','补丁不匹配','同一目标','已经存在',
    '取失败码','按码取类型',
]

#事件 fs/write-intent(target, actor, next) @mode waterfall：next() 为无条件写入，第一个返回意图的监听器独占本次决策。
#事件 fs/edit-intent(target, actor, next) @mode waterfall：next() 为无条件编辑，第一个返回的守卫独占本次决策。
#事件 fs/observed(target, observation, actor) @mode emit：监听器须同步记录观察，抛错则工具调用失败。

class 文件系统(服务):
    '抽象提供方；别名间身份稳定，变更原子。'
    def __init__(自身,ctx):
        super().__init__(ctx,'fs')

    @property
    def 沙箱模式(自身):
        '基类不隔离，返回 None；升级是否放宽按每次调用检查。'
        return None

    def 解析(自身,路径,选项=None):
        '把路径解析成稳定目标。相对路径相对选项 cwd，同一文件同一 targetKey。'
        raise NotImplementedError('未实现 FileSystem.resolve')

    def 进程路径(自身,目标):
        '返回执行世界里子进程可打开的绝对路径，与 targetKey 分开。'
        raise NotImplementedError('未实现 FileSystem.processPath')

    def 宿主路径转进程路径(自身,宿主路径):
        '把宿主绝对路径映到执行世界的同一文件；基类无映射时返回 None。'
        return None

    def 文件网址(自身,目标):
        '返回执行世界中的 file URI；宿主与执行平台可能不同，编码由后端负责。'
        raise NotImplementedError('未实现 FileSystem.fileUrl')

    def 包含(自身,父目标,子目标):
        '测试规范包含，不解析目标键。子目标是父或其后代时为真。'
        raise NotImplementedError('未实现 FileSystem.contains')

    def 状态(自身,目标):
        '返回元数据；不存在时为 None，不含内容。'
        raise NotImplementedError('未实现 FileSystem.stat')

    def 链接状态(自身,路径,选项=None):
        '末段为符号链接时不跟随。这是路径形态，供调用方在解析跟随之前拒绝。'
        raise NotImplementedError('未实现 FileSystem.lstat')

    def 读取文本(自身,目标):
        '把整个普通文件读成一个已解码字符串。'
        raise NotImplementedError('未实现 FileSystem.readText')

    def 流文本(自身,目标):
        '按已解码文本块迭代。跨块 UTF-8 与二进制拒绝由后端处理。'
        raise NotImplementedError('未实现 FileSystem.streamText')

    def 读取字节(自身,目标,最大字节):
        '读取原始字节。超过最大字节抛 FS_TOO_LARGE，不返回截断内容。'
        raise NotImplementedError('未实现 FileSystem.readBytes')

    def 读取字节范围(自身,目标,范围,信号=None):
        '从 offset 起读 length 字节。范围越过末尾时返回较短的数据。'
        raise NotImplementedError('未实现 FileSystem.readByteRange')

    def 列目录(自身,目标):
        '按名称顺序列举直接子项，只给目标和元数据，不读内容。'
        raise NotImplementedError('未实现 FileSystem.listDir')

    def 写文本(自身,目标,内容,期望=None,沙箱政策=None):
        '原子写入 UTF-8。期望用于过期守卫；沙箱政策仅沙箱后端围栏。'
        raise NotImplementedError('未实现 FileSystem.writeText')

    def 编辑文本(自身,目标,编辑,期望=None,沙箱政策=None):
        '原子编辑字面量。有期望时过期抛 FS_STALE_VERSION；仅沙箱后端围栏。'
        raise NotImplementedError('未实现 FileSystem.editText')

default=文件系统
