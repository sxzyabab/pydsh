'JSONL 持久化配置：根目录、压缩模式、冷读缓存与写批延迟'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ...会话持久化 import 默认冷读缓存容量,默认写批最大延迟毫秒,写批延迟上限毫秒
from ...会话持久化 import 持久化错误
from ..格式.格式 import 默认压缩

__all__=[
    'jsonl持久化配置','jsonl持久化配置模式','配置',
]


@数据类(frozen=True)
class jsonl持久化配置:
    '会话文件放在哪，以及怎么压缩、冷读缓存多大、写批最多等多久'
    根目录:str
    压缩:str
    冷读容量:int
    写批延迟:int


class jsonl持久化配置模式:
    '根目录必填。压缩缺省 zstd。已退役的旧键出现即拒绝'

    def 校验数据(自身,数据:dict|None=None)->jsonl持久化配置:
        '缺根就拒绝加载。配置文件在这里核，后面的协调器不再核同一组数'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise 持久化错误('session-persistence-jsonl: 配置必须是对象')
        if 'packChunks' in 数据:
            raise 持久化错误('session-persistence-jsonl: packChunks 已退役，不再接受该配置')
        for 键名 in 数据:
            if 键名 not in ('root','compression','preparedSessionCacheSize','writeBatchMaxDelayMs'):
                raise 持久化错误(f'session-persistence-jsonl: 未知配置键 {键名!r}')
        根=数据['root'] if 'root' in 数据 else None
        if type(根) is not str or len(根.strip())==0:
            raise 持久化错误('session-persistence-jsonl: root 必填')
        压缩=数据['compression'] if 'compression' in 数据 else None
        if 压缩 is None:
            压缩=默认压缩
        if type(压缩) is not str or len(压缩)==0:
            raise 持久化错误('session-persistence-jsonl: compression 必须是非空字符串')
        冷读容量=数据['preparedSessionCacheSize'] if 'preparedSessionCacheSize' in 数据 and 数据['preparedSessionCacheSize'] is not None else 默认冷读缓存容量
        延迟=数据['writeBatchMaxDelayMs'] if 'writeBatchMaxDelayMs' in 数据 and 数据['writeBatchMaxDelayMs'] is not None else 默认写批最大延迟毫秒
        if isinstance(冷读容量,bool) or type(冷读容量) is not int or 冷读容量<1:
            raise 持久化错误('session-persistence-jsonl: preparedSessionCacheSize 必须是正整数')
        if isinstance(延迟,bool) or type(延迟) is not int or 延迟<1 or 延迟>写批延迟上限毫秒:
            raise 持久化错误(f'session-persistence-jsonl: writeBatchMaxDelayMs 必须是 1 到 {写批延迟上限毫秒} 之间的整数')
        return jsonl持久化配置(根,压缩,冷读容量,延迟)


配置=jsonl持久化配置模式()
