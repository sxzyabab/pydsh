'合并判定按 deny、ask、allow、none 从严到松。钩子输出列表是同一个钩子点上按顺序收集的结果'
from __future__ import annotations
lazy from .类型 import 合并结果

合并判定=('allow','ask','deny','none')#合并后的判定

合并结果字段=('decision','reason','stop','stopReason','additionalContext','systemMessages')#合并后的钩子结果字段

class 合并工具:
    '同一钩子点上多条钩子输出的折合'
    @staticmethod
    def 合并钩子输出(钩子输出列表:list)->合并结果:
        '按优先级把同一钩子点的结果折成一份。空列表给出中性结果'
        #deny 严于 ask 严于 allow；同档原因按钩子顺序收集
        最高=0
        档位原因={}
        停止=False
        停止原因=None
        附加上下文=[]
        系统消息列表=[]
        for 钩子输出 in 钩子输出列表:
            判定=钩子输出.判定
            if 判定=='deny' or 判定=='block':#拒绝与阻断最严
                严度分=3#最严
            elif 判定=='ask':#询问次之
                严度分=2#次严
            elif 判定=='approve' or 判定=='allow':#批准与允许最松
                严度分=1#最松
            else:
                严度分=0#无判定
            if 严度分>最高:
                最高=严度分
            原因=钩子输出.原因
            if (严度分==3 or 严度分==2) and 原因 is not None and len(原因)>0:
                if 严度分 not in 档位原因:
                    档位原因[严度分]=[]
                档位原因[严度分].append(原因)
            if 钩子输出.继续 is False and (not 停止):
                停止=True
                停止原因=钩子输出.停止原因
            附加=钩子输出.附加上下文
            if 附加 is not None and len(附加)>0:
                附加上下文.append(附加)
            系统=钩子输出.系统消息
            if 系统 is not None and len(系统)>0:
                系统消息列表.append(系统)
        #胜出档的原因拼进结果；停过才写 stopReason
        胜出原因列表=档位原因[最高] if 最高 in 档位原因 else []
        原因文本=None
        if len(胜出原因列表)>0:
            原因文本='\n\n'.join(胜出原因列表)
        if 最高==3:#最严为拒绝
            合并判定值='deny'#拒绝
        elif 最高==2:#次严为询问
            合并判定值='ask'#询问
        elif 最高==1:#有允许
            合并判定值='allow'#允许
        else:
            合并判定值='none'#无人表态
        return 合并结果(合并判定值,停止,tuple(附加上下文),tuple(系统消息列表),原因文本,停止原因)
