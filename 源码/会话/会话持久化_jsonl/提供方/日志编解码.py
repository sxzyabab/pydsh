'日志字节的编解码、物化发布与追加'
import json,os,secrets,sys
from ....基础设施.通用工具 import 紧凑json编码
from ...会话持久化 import 持久化错误, 撕裂标记
from ..格式.格式 import (
    日志路径,
    会话目录,
    项目目录,
    扫描日志,
    头转头行,
    事件行文本,
)
from ..格式.zstd编解码 import (
    压缩zstd帧,
    解压zstd帧,
    扫描zstd帧,
    解压zstd前缀,
    创建zstd帧解码器,
)
from ..异常 import 会话文件错误 as zstd帧错误
from ..存储与代次.代次.身份 import 同步目录
from ..平台.win32 import 发布新文件视窗
from .代次数据 import 断言zstd头帧

__all__=['日志编解码面']

class 日志编解码面:
    '把内存事件编成代文件字节，并安全追加'

    def 解码日志字节(自身,原始,信号=None):
        '解码明文或 zstd 日志，含撕裂尾恢复'
        if 自身.压缩=='none':
            扫描=扫描日志(原始)
            已提交=扫描.get('committedBytes',len(原始))
            损伤=None if 已提交==len(原始) else 撕裂标记(已提交)
            return {
                'meta':扫描['meta'],
                'inheritedEventCount':扫描['inheritedEventCount'],
                'events':扫描['events'],
                'eventState':扫描['eventState'],
                '撕裂标记':损伤,
                'status':'current',
            }
        return 自身.读取zstd前缀(原始,信号)

    def 读取zstd前缀(自身,缓冲,信号=None):
        '解码完整帧，并从撕裂末帧保留完整 JSONL 记录'
        扫描=扫描zstd帧(缓冲)
        帧列表=扫描.帧列表
        撕裂起点=扫描.撕裂起点
        if len(帧列表)==0:
            raise 持久化错误('Zstandard 会话日志为空或缺少头')
        解码器=创建zstd帧解码器()
        try:
            产出=list(解码器.解码(缓冲,帧列表))
            if len(产出)==0:
                raise 持久化错误('Zstandard 会话日志为空或缺少头')
            断言zstd头帧(产出[0])
            明文=b''.join(产出)
            扫描结果=扫描日志(明文)
            if 扫描结果.get('committedBytes',len(明文))!=len(明文):#完整帧内部不得再有撕裂行
                raise 持久化错误('Zstandard 会话日志损坏：完整帧里含有撕裂的 JSONL 记录')
            完整事件数=len(扫描结果['events'])
            恢复尾=[]
            截断点=None
            if 撕裂起点 is not None:
                截断点=撕裂起点
                try:
                    恢复=解压zstd前缀(缓冲[撕裂起点:])
                except zstd帧错误:
                    恢复=b''
                换行=恢复.rfind(b'\n')
                if 换行>=0:
                    合并=明文+恢复[:换行+1]
                    再扫=扫描日志(合并)
                    恢复尾=list(再扫['events'][完整事件数:])
                    #打开写句柄的游标含恢复尾；首次追加前截断撕裂字节再重写恢复尾
                    扫描结果=再扫
            return {
                'meta':扫描结果['meta'],
                'inheritedEventCount':扫描结果['inheritedEventCount'],
                'events':扫描结果['events'],
                'eventState':扫描结果['eventState'],
                '撕裂标记':None if 截断点 is None else 撕裂标记(截断点,tuple(恢复尾)),
                'status':'current',
            }
        finally:
            解码器.关闭()

    def 编码物化(自身,元,继承事件数,事件列表):
        '编码头与首批，不合并它们的帧边界'
        会话头值=头转头行(元,继承事件数 if 元.get('isSeeded') else None)
        会话头行=紧凑json编码(会话头值)+'\n'
        if len(事件列表)==0:
            return 压缩zstd帧(会话头行) if 自身.压缩=='zstd' else 会话头行.encode('utf-8')
        体=事件行文本(事件列表)+'\n'
        if 自身.压缩=='none':
            return (会话头行+体).encode('utf-8')
        return 压缩zstd帧(会话头行)+压缩zstd帧(体)

    def 物化(自身,会话头,继承事件数,事件列表):
        '原子发布头（及可选首批）到当代代文件'
        内容=自身.编码物化(会话头,继承事件数,事件列表)
        目录=会话目录(自身.根,会话头.get('cwd'),会话头['id'])
        项目=项目目录(自身.根,会话头.get('cwd'))
        最终=日志路径(自身.根,会话头,自身.压缩)
        if 自身.解析目录内代(目录) is not None:
            raise 持久化错误(f'拒绝物化 "{会话头["id"]}"：磁盘上已有日志（请改为打开它）')
        if sys.platform=='win32':
            os.makedirs(自身.根,exist_ok=True)
            os.makedirs(项目,exist_ok=True)
            os.makedirs(目录,exist_ok=True)
            临时=自身.写已同步临时(最终,内容)
            try:
                发布新文件视窗(临时,最终)
            except BaseException:
                try:
                    os.remove(临时)
                except OSError:
                    pass#清临时失败仍抛出发布错误
                raise
            return
        #POSIX：独占写临时、硬链接发布、fsync 目录
        os.makedirs(目录,mode=0o700,exist_ok=True)
        临时=自身.写已同步临时(最终,内容)
        try:
            os.link(临时,最终)
        except BaseException:
            try:
                os.remove(临时)
            except OSError:
                pass#清临时失败仍抛出发布错误
            raise
        同步目录(目录)
        try:
            os.remove(临时)
        except OSError:
            pass#链接已经发布，临时名删不掉也算完成

    def 写已同步临时(自身,最终路径,内容):
        '写出已 fsync 临时文件'
        if isinstance(内容,str):
            内容=内容.encode('utf-8')
        临时=f'{最终路径}.{secrets.token_hex(6)}.tmp'
        描述符=os.open(临时,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)#独占创建，避免撞上已有临时文件
        try:
            os.write(描述符,内容)
            os.fsync(描述符)
        finally:
            os.close(描述符)
        return 临时

    def 追加行(自身,元,事件列表):
        '追加并 fsync；失败时回滚部分写入'
        体=事件行文本(事件列表)+'\n'
        内容=压缩zstd帧(体) if 自身.压缩=='zstd' else 体.encode('utf-8')
        路径=日志路径(自身.根,元,自身.压缩)
        with open(路径,'r+b') as 文件:#读写打开以便失败回滚
            之前=os.fstat(文件.fileno()).st_size
            文件.seek(0,os.SEEK_END)
            try:
                文件.write(内容)
                文件.flush()
                os.fsync(文件.fileno())
            except BaseException as 错误:
                try:
                    文件.truncate(之前)
                    文件.flush()
                    os.fsync(文件.fileno())
                except BaseException as 回滚:
                    raise ExceptionGroup(f'回滚对 "{路径}" 的追加失败',[错误,回滚])
                raise

    def 截断撕裂尾(自身,会话头,截到):
        '在首次新追加前耐久截断撕裂物理尾巴'
        路径=日志路径(自身.根,会话头,自身.压缩)
        with open(路径,'r+b') as 文件:
            文件.truncate(截到)
            文件.flush()
            os.fsync(文件.fileno())
        if hasattr(自身.上下文,'日志'):
            自身.上下文.日志.警告(f'session-persistence-jsonl：会话 "{会话头["id"]}" 从撕裂的尾部恢复；不完整的尾部字节已丢弃')
