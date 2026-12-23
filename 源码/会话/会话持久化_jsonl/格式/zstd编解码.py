'JSONL 持久化后端的 Zstandard 帧原语'
from __future__ import annotations
from io import BytesIO
import zstandard as zstd
from dataclasses import dataclass as 数据类
from ..异常 import 会话文件错误

__all__=[
    'ZSTD魔数','帧区间','帧扫描结果','帧工具',
]

ZSTD魔数=0xFD2FB528#Zstandard 帧魔数（小端）


@数据类(frozen=True)
class 帧区间:
    '一条完整 Zstandard 帧在缓冲里的字节区间'
    起点:int
    终点:int


@数据类(frozen=True)
class 帧扫描结果:
    '完整帧列表。撕裂起点缺席表示缓冲停在帧边界上'
    帧列表:tuple
    撕裂起点:int|None=None


class 帧工具:
    'Zstandard 帧的压缩、解压与不解压边界扫描'

    @staticmethod
    def 压缩帧(明文:str|bytes)->bytes:
        '压缩一条可独立解码且带校验和的 Zstandard 帧'
        if isinstance(明文,str):
            明文=明文.encode('utf-8')
        压缩器=zstd.ZstdCompressor(write_checksum=True)#带校验和
        return 压缩器.compress(明文)

    @staticmethod
    def 解压帧(载荷:bytes)->bytes:
        '解压完整帧并校验；多帧拼接时读尽全部明文'
        解压器=zstd.ZstdDecompressor()
        try:
            with 解压器.stream_reader(BytesIO(载荷)) as 阅读器:
                return 阅读器.read()
        except zstd.ZstdError as 错误:
            raise 会话文件错误('Zstandard 会话日志损坏：帧校验失败') from 错误

    @staticmethod
    def 扫描帧(缓冲:bytes|memoryview,最大帧数:int|None=None)->帧扫描结果:
        '在不解压的情况下定位完整帧；EOF 落在末帧内则返回撕裂起点'
        if isinstance(缓冲,memoryview):
            缓冲=bytes(缓冲)
        帧列表=[]
        偏移=0

        #逐帧读魔数和帧头，缓冲不够就停在这一帧的起点
        while 偏移<len(缓冲):
            起点=偏移
            if len(缓冲)-偏移<4:
                return 帧扫描结果(tuple(帧列表),起点)
            if int.from_bytes(缓冲[偏移:偏移+4],'little')!=ZSTD魔数:
                raise 会话文件错误(f'损坏的 Zstandard 会话日志：字节 {偏移} 处的帧魔数非法')
            偏移+=4
            if 偏移==len(缓冲):
                return 帧扫描结果(tuple(帧列表),起点)
            描述符=缓冲[偏移]
            偏移+=1
            if (描述符&0x18)!=0:#保留位
                raise 会话文件错误(f'损坏的 Zstandard 会话日志：字节 {偏移-1} 处的帧头保留位被置位')
            内容大小标志=描述符>>6
            单段=(描述符&0x20)!=0
            有校验和=(描述符&0x04)!=0
            字典标志=描述符&0x03
            字典字节=4 if 字典标志==3 else 字典标志
            内容大小字节=(1 if 单段 else 0) if 内容大小标志==0 else (1<<内容大小标志)
            剩余头=(0 if 单段 else 1)+字典字节+内容大小字节
            if len(缓冲)-偏移<剩余头:
                return 帧扫描结果(tuple(帧列表),起点)
            偏移+=剩余头

            #按块走到末块；保留块类型直接拒绝
            while True:
                if len(缓冲)-偏移<3:
                    return 帧扫描结果(tuple(帧列表),起点)
                块头=int.from_bytes(缓冲[偏移:偏移+3],'little')
                偏移+=3
                末块=(块头&1)!=0
                块类型=(块头>>1)&0x03
                块大小=块头>>3
                if 块类型==0x03:#保留块类型
                    raise 会话文件错误(f'损坏的 Zstandard 会话日志：字节 {偏移-3} 处的保留块类型')
                载荷字节=1 if 块类型==0x01 else 块大小
                if len(缓冲)-偏移<载荷字节:
                    return 帧扫描结果(tuple(帧列表),起点)
                偏移+=载荷字节
                if 末块:
                    break
            if 有校验和:
                if len(缓冲)-偏移<4:
                    return 帧扫描结果(tuple(帧列表),起点)
                偏移+=4
            帧列表.append(帧区间(起点,偏移))
            if 最大帧数 is not None and len(帧列表)>=最大帧数:
                return 帧扫描结果(tuple(帧列表))
        return 帧扫描结果(tuple(帧列表))

    @staticmethod
    def 解压前缀(输入:str|bytes)->bytes:
        '从不完整末帧的可用字节恢复明文；调用方须先确立撕裂边界'
        if isinstance(输入,str):
            输入=输入.encode('utf-8')
        解压器=zstd.ZstdDecompressor()
        块列表=[]
        try:
            with 解压器.stream_reader(BytesIO(输入)) as 阅读器:
                while True:
                    try:
                        明文块=阅读器.read(65536)
                    except zstd.ZstdError:#不完整帧/校验未完成
                        break
                    if not 明文块:
                        break
                    块列表.append(明文块)
        except zstd.ZstdError:#开流即失败
            return b''.join(块列表)
        return b''.join(块列表)

    @staticmethod
    def 解压帧列表(源:bytes,帧列表:tuple|list)->list:
        '按源顺序解压并校验一批完整帧；任一帧失败即整批失败'
        明文列表=[]
        for 压缩帧 in 帧列表:
            try:
                明文列表.append(帧工具.解压帧(源[压缩帧.起点:压缩帧.终点]))
            except 会话文件错误 as 错误:
                raise 会话文件错误(
                    f'损坏的 Zstandard 会话日志：字节 {压缩帧.起点} 处的帧未通过校验') from 错误
        return 明文列表

