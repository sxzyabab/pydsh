'内存里的导出 ZIP。打开时只读中央目录，条目要的时候再解压'
from __future__ import annotations
lazy import io,zipfile
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 导出来源错误,导出条目错误,导入已停止
if 仅类型检查:
    from threading import Event as 事件门闩
__all__=['打开导出压缩包','导出压缩包','导出条目信息','导出遍']

切片字节=64*1024#超限时按这个粒度停手，块大小只影响内存峰值
存储法=0#ZIP 的 STORED 方法号。这个方法按压缩大小原样拷贝，两个大小必须一致


@数据类(frozen=True)
class 导出条目信息:
    '中央目录里的一条。大小是压缩后字节，原始大小是声明的解压后字节，压缩是 ZIP 方法号'
    名称:str
    大小:int
    原始大小:int
    压缩:int

    def 断言未超限(自身,最大条目字节:int):
        '''声明或存储的大小已经超限，或存储法的两个大小对不上时抛错。

        两个大小都在中央目录里声明，条目没解压就能判，所以这一步在流过与读取之前做。'''
        if 自身.原始大小>最大条目字节:
            raise 导出条目错误(
                f'{自身.名称} 声明解压后有 {自身.原始大小} 字节，超过 {最大条目字节} 字节的单条上限',
                True,
            )
        if 自身.大小>最大条目字节:
            raise 导出条目错误(
                f'{自身.名称} 存储了 {自身.大小} 字节，超过 {最大条目字节} 字节的单条上限',
                True,
            )
        if 自身.压缩==存储法 and 自身.大小!=自身.原始大小:
            raise 导出条目错误(
                f'{自身.名称} 声明解压后有 {自身.原始大小} 字节，实际存储 {自身.大小} 字节',
                False,
            )


class 导出遍:
    '压缩包一遍的处理方。子类实现选择、拒绝与收下三个动作'
    def 选择条目(自身,条目:导出条目信息)->bool:
        '这一条要不要解压。返回 True 才交给后面的收下'
        raise NotImplementedError('导出遍子类必须实现 选择条目')

    def 拒绝条目(自身,条目:导出条目信息,错误:导出条目错误):
        '这一条超限或解压失败。整包继续，由处理方记下原因'
        raise NotImplementedError('导出遍子类必须实现 拒绝条目')

    def 收下条目(自身,条目:导出条目信息,数据:bytes):
        '解压出的整条字节。处理完这一条才会读下一条'
        raise NotImplementedError('导出遍子类必须实现 收下条目')


class 导出压缩包:
    '已经打开的导出压缩包。目录按中央目录顺序，最大条目字节是单条解压上限'
    def __init__(自身,压缩:zipfile.ZipFile,目录:list,最大条目字节:int):
        '记下底层 ZIP、条目目录与单条上限'
        自身.压缩=压缩
        自身.目录=目录
        自身.最大条目字节=最大条目字节

    def 关闭(自身):
        '关掉底层 ZIP。导入结束时调用'
        自身.压缩.close()

    def 流过(自身,遍:导出遍,停止门闩:事件门闩):
        '''按条目顺序走一遍。只要被选中的才解压。

        单条不合格（声明超限、数据坏了）只交给处理方记跳过，整包继续；
        停止标记置位则整包停下，已写过的会话留着。'''
        for 信息 in 自身.目录:
            if 停止门闩.is_set():
                raise 导入已停止()
            #声明尺寸与解压都在同一个 try 里：这两类失败对处理方是同一种处置
            try:
                信息.断言未超限(自身.最大条目字节)
                if 遍.选择条目(信息) is not True:
                    continue
                数据=自身._读取整条(信息)
            except 导出条目错误 as 错误:
                遍.拒绝条目(信息,错误)
                continue
            遍.收下条目(信息,数据)

    def 读取(自身,名称:str,停止门闩:事件门闩)->bytes|None:
        '按名读一条。没有这条时没有结果'
        if 停止门闩.is_set():
            raise 导入已停止()
        信息=自身._查找条目(名称)
        if 信息 is None:
            return None
        信息.断言未超限(自身.最大条目字节)
        return 自身._读取整条(信息)

    def _查找条目(自身,名称:str)->导出条目信息|None:
        '按名在中央目录里找。没有这条时没有结果'
        for 条目 in 自身.目录:
            if 条目.名称==名称:
                return 条目
        return None

    def _读取整条(自身,信息:导出条目信息)->bytes:
        '按块读出解压字节。超过上限或声明大小就停'
        try:
            句柄=自身.压缩.open(信息.名称,'r')
        except Exception as 错误:
            raise 导出条目错误(f'{信息.名称} 无法解压',False) from 错误
        块列表=[]
        收到字节数=0
        #边读边核：声明的大小可能被伪造，实际字节数超了要当场停，不能等读完
        try:
            while True:
                数据块=句柄.read(切片字节)
                if 数据块 is None or len(数据块)==0:
                    break
                收到字节数=收到字节数+len(数据块)
                if 收到字节数>自身.最大条目字节:
                    raise 导出条目错误(
                        f'{信息.名称} 解压后超过 {自身.最大条目字节} 字节的单条上限',
                        True,
                    )
                if 收到字节数>信息.原始大小:
                    raise 导出条目错误(
                        f'{信息.名称} 解压后超过它声明的 {信息.原始大小} 字节',
                        False,
                    )
                块列表.append(数据块)
        except 导出条目错误:
            raise
        except Exception as 错误:
            raise 导出条目错误(f'{信息.名称} 无法解压',False) from 错误
        finally:
            句柄.close()
        return b''.join(块列表)


def 打开导出压缩包(字节:bytes,最大条目字节:int)->导出压缩包:
    '打开一份内存 ZIP。同名条目超过一条就整包拒绝'
    try:
        压缩=zipfile.ZipFile(io.BytesIO(字节),'r',metadata_encoding='utf-8')
    except zipfile.BadZipFile as 错误:
        raise 导出来源错误('unreadable-archive','上传的文件不是可读的 ZIP 压缩包') from 错误
    #读目录失败时底层句柄已经拿到，必须先关掉再抛，否则内存里的那份 ZIP 不放
    try:
        目录=读取目录(压缩)
    except BaseException:
        压缩.close()
        raise
    return 导出压缩包(压缩,目录,最大条目字节)


def 读取目录(压缩:zipfile.ZipFile)->list:
    '''中央目录读成条目表。同名条目会让按名读取产生歧义，整包拒绝。

    只记中央目录声明的数字，不解压任何条目。'''
    见过=set()
    目录=[]
    try:
        for 信息 in 压缩.infolist():
            if 信息.filename in 见过:
                raise 导出来源错误('unreadable-archive',f'压缩包里有多条名为 {信息.filename} 的条目')
            见过.add(信息.filename)
            目录.append(导出条目信息(信息.filename,信息.compress_size,信息.file_size,信息.compress_type))
    except 导出来源错误:
        raise
    except Exception as 错误:
        raise 导出来源错误('unreadable-archive','上传的文件不是可读的 ZIP 压缩包') from 错误
    return 目录
