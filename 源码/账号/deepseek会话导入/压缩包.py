'内存里的导出 ZIP。打开时只读中央目录，条目要的时候再解压'
import io,zipfile
from .异常 import 导出来源错误,导出条目错误,导入已停止
__all__=['打开导出压缩包','导出压缩包','导出条目信息']

切片字节=64*1024#上游流式解压让出前的块大小，超限时按这个粒度停手

class 导出条目信息:
    '中央目录里的一条'
    def __init__(自身,名称,大小,原始大小,压缩):
        '大小是压缩后字节，原始大小是声明的解压后字节，压缩是 ZIP 方法号'
        自身.名称=名称
        自身.大小=大小
        自身.原始大小=原始大小
        自身.压缩=压缩

class 导出压缩包:
    '已经打开的导出压缩包'
    def __init__(自身,压缩,目录,最大条目字节):
        '目录按中央目录顺序。最大条目字节是单条解压上限'
        自身.压缩=压缩
        自身.目录=目录
        自身.最大条目字节=最大条目字节

    def 关闭(自身):
        '关掉底层 ZIP。导入结束时调用'
        自身.压缩.close()

    def 流过(自身,处理,停止):
        '按条目顺序走一遍。只要被选中的才解压，条目之间看停止标记'
        if 停止.is_set():
            raise 导入已停止()
        for 信息 in 自身.目录:
            if 停止.is_set():
                raise 导入已停止()
            尺寸错误=条目尺寸错误(信息,自身.最大条目字节)
            if 尺寸错误 is not None:
                处理.拒绝(信息,尺寸错误)
                continue
            if 处理.选择(信息) is not True:
                continue
            try:
                数据=自身._读全(信息)
            except 导出条目错误 as 错误:
                处理.拒绝(信息,错误)
                continue
            处理.收下(信息,数据)

    def 读取(自身,名称,停止):
        '按名读一条。没有这条时没有结果'
        if 停止.is_set():
            raise 导入已停止()
        信息=None
        for 条目 in 自身.目录:
            if 条目.名称==名称:
                信息=条目
                break
        if 信息 is None:
            return None
        尺寸错误=条目尺寸错误(信息,自身.最大条目字节)
        if 尺寸错误 is not None:
            raise 尺寸错误
        return 自身._读全(信息)

    def _读全(自身,信息):
        '按块读出解压字节。超过上限或声明大小就停'
        try:
            句柄=自身.压缩.open(信息.名称,'r')
        except Exception as 错误:
            raise 导出条目错误(信息.名称+' 无法解压',False) from 错误
        块表=[]
        收到=0
        try:
            while True:
                块=句柄.read(切片字节)
                if 块 is None or len(块)==0:
                    break
                收到=收到+len(块)
                if 收到>自身.最大条目字节:
                    raise 导出条目错误(
                        信息.名称+' 解压后超过 '+str(自身.最大条目字节)+' 字节的单条上限',
                        True,
                    )
                if 收到>信息.原始大小:
                    raise 导出条目错误(
                        信息.名称+' 解压后超过它声明的 '+str(信息.原始大小)+' 字节',
                        False,
                    )
                块表.append(块)
        except 导出条目错误:
            raise
        except Exception as 错误:
            raise 导出条目错误(信息.名称+' 无法解压',False) from 错误
        finally:
            句柄.close()
        return 拼接(块表)

def 打开导出压缩包(字节,最大条目字节):
    '打开一份内存 ZIP。同名条目超过一条就整包拒绝'
    try:
        压缩=zipfile.ZipFile(io.BytesIO(字节),'r',metadata_encoding='utf-8')
    except zipfile.BadZipFile as 错误:
        raise 导出来源错误('unreadable-archive','上传的文件不是可读的 ZIP 压缩包') from 错误
    见过=set()
    目录=[]
    try:
        for 信息 in 压缩.infolist():
            if 信息.filename in 见过:
                raise 导出来源错误('unreadable-archive','压缩包里有多条名为 '+信息.filename+' 的条目')
            见过.add(信息.filename)
            目录.append(导出条目信息(信息.filename,信息.compress_size,信息.file_size,信息.compress_type))
    except 导出来源错误:
        压缩.close()
        raise
    except Exception as 错误:
        压缩.close()
        raise 导出来源错误('unreadable-archive','上传的文件不是可读的 ZIP 压缩包') from 错误
    return 导出压缩包(压缩,目录,最大条目字节)

def 条目尺寸错误(条目,最大条目字节):
    '声明或存储的大小已经超限，或存储法的两个大小对不上。通过时没有结果'
    if 条目.原始大小>最大条目字节:
        return 导出条目错误(
            条目.名称+' 声明解压后有 '+str(条目.原始大小)+' 字节，超过 '+str(最大条目字节)+' 字节的单条上限',
            True,
        )
    if 条目.大小>最大条目字节:
        return 导出条目错误(
            条目.名称+' 存储了 '+str(条目.大小)+' 字节，超过 '+str(最大条目字节)+' 字节的单条上限',
            True,
        )
    #ZIP 存储法按压缩大小原样拷贝，声明大小必须和存储大小一致
    if 条目.压缩==0 and 条目.大小!=条目.原始大小:
        return 导出条目错误(
            条目.名称+' 声明解压后有 '+str(条目.原始大小)+' 字节，实际存储 '+str(条目.大小)+' 字节',
            False,
        )
    return None

def 拼接(块表):
    '把已经收下的块拼成一段'
    数据=bytearray()
    for 块 in 块表:
        数据.extend(块)
    return bytes(数据)
