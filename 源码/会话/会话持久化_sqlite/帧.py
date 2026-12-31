'帧编解码：一批事件编成一帧，用 zstd 压缩或存纯文本。codec 值写进库，读时自解释'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ..会话持久化_jsonl import 帧工具

__all__=['帧存储纯文本','帧存储zstd','帧codec约束','编码帧','解码帧']

帧存储纯文本=0#UTF-8 JSON 行
帧存储zstd=1#一整个 zstd 帧
帧codec约束=f'codec INTEGER NOT NULL CHECK(codec IN ({帧存储纯文本}, {帧存储zstd}))'#建表时复用，避免两处各写一遍取值


@数据类(frozen=True)
class 帧载荷:
    '一帧写进库之前的存储编码、字节和条数。存储编码是库里的整数，不是事件种类'
    存储编码:int
    字节:bytes
    条数:int


def 编码帧(行列表:list,压缩方式:str)->帧载荷:
    '把一批事件 JSON 文本编成一帧。压缩后没变小就存纯文本'
    明文='\n'.join(行列表).encode('utf-8')
    if 压缩方式=='zstd':
        压缩后=帧工具.压缩帧(明文)
        if len(压缩后)<len(明文):
            return 帧载荷(帧存储zstd,压缩后,len(行列表))
    return 帧载荷(帧存储纯文本,明文,len(行列表))


def 解码帧(codec:int,字节:bytes)->list:
    '把一帧还原成每行事件 JSON 文本。未知 codec 抛错'
    if codec==帧存储纯文本:
        return bytes(字节).decode('utf-8').split('\n')
    if codec==帧存储zstd:
        return 帧工具.解压帧(bytes(字节)).decode('utf-8').split('\n')
    raise ValueError(f'未知的 SQLite 帧 codec {codec!r}')
