'朗读文本的口语长度估算与分段。每段由一次合成请求读出，所以提前停止时后面的段不会被提交'
from __future__ import annotations
lazy from bisect import bisect_right as 右侧插入点
lazy from dataclasses import dataclass as 数据类
lazy from unicodedata import category as 字符类别

__all__=['文本范围','分段规则','朗读分段工具']

强停顿符='。！？；.!?;\n'#一句话结束；换行也算句末
弱停顿符='，,'#一个分句结束
单元上限=100#没有停顿标记的一长串，最多按这么多码元断开


@数据类(frozen=True)
class 文本范围:
    '朗读文本里的半开区间，单位是 UTF-16 码元；一次合成请求读一段'
    起点:int
    终点:int


@数据类(frozen=True)
class 分段规则:
    '一段的估算时长上限，以及提供方一次肯接的码元上限'
    目标毫秒:int
    最大码元:int


class 朗读分段工具:
    '朗读文本的可读判定、码元前缀与切段'
    @staticmethod
    def 可读(字符:str)->bool:
        '字母或数字。标点与空白不读出声'
        return 字符类别(字符)[0] in ('L','N')

    @staticmethod
    def 停顿(标记:str,下一字符:str|None)->bool:
        'ASCII 标点后面紧跟字母或数字时不停顿，如 3.14 与 a,b'
        if 标记 not in 强停顿符 and 标记 not in 弱停顿符:
            return False
        if 标记=='\n' or ord(标记)>0x7F:
            return True
        if 下一字符 is None:
            return True
        return not (下一字符.isascii() and 下一字符.isalnum())

    @staticmethod
    def 码元前缀(文本:str)->list:
        '每个码点起点处的 UTF-16 偏移，末尾多一项总长'
        前缀=[0]
        for 字符 in 文本:
            前缀.append(前缀[-1]+(2 if ord(字符)>0xFFFF else 1))
        return 前缀

    @staticmethod
    def 切成段(文本:str,规则:分段规则)->list:
        '''把朗读文本切成逐段合成的段。

        估算达到目标时遇到句末就收，达到 1.5 倍时遇到分句标点也收，达到 2 倍时任意处收；
        剩下的尾巴不足目标一半就并进前一段。没有字母数字的文本不产生任何段
        '''
        上限=min(单元上限,规则.最大码元)
        字符表=list(文本)
        前缀=朗读分段工具.码元前缀(文本)
        分句表=[]
        起点=0
        序号=0
        while 序号<len(字符表):
            下一=字符表[序号+1] if 序号+1<len(字符表) else None
            if 朗读分段工具.停顿(字符表[序号],下一):
                分句表.append(文本范围(起点,前缀[序号+1]))
                起点=前缀[序号+1]
            序号=序号+1
        if 起点<前缀[-1]:
            分句表.append(文本范围(起点,前缀[-1]))
        单元表=[]
        for 分句范围 in 分句表:
            片表=[]
            字符起点集=set(前缀)
            片起点=分句范围.起点
            while 分句范围.终点-片起点>上限:
                终点=片起点+上限
                空格序号=右侧插入点(前缀,终点-1)-1
                空格=None
                while 空格序号>=0 and 前缀[空格序号]>片起点:
                    if 字符表[空格序号]==' ':
                        空格=前缀[空格序号]
                        break
                    空格序号=空格序号-1
                if 空格 is not None:
                    终点=空格+1
                elif 终点-1>片起点 and 终点 not in 字符起点集:
                    终点=终点-1#切点落在代理对中间，退一个码元
                片表.append(文本范围(片起点,终点))
                片起点=终点
            片表.append(文本范围(片起点,分句范围.终点))
            for 片 in 片表:
                起=右侧插入点(前缀,片.起点)-1
                止=右侧插入点(前缀,片.终点)-1
                片段=''.join(字符表[起:止])
                末=片段[-1] if 片段!='' else ''
                if 末 in 强停顿符:
                    尾巴='strong'
                elif 末 in 弱停顿符 or 末==' ':
                    尾巴='weak'
                else:
                    尾巴='hard'
                片段字符表=list(片段)
                合计毫秒=0
                片段序号=0
                while 片段序号<len(片段字符表):
                    片段下一=片段字符表[片段序号+1] if 片段序号+1<len(片段字符表) else None
                    字符=片段字符表[片段序号]
                    if 朗读分段工具.可读(字符):
                        码=ord(字符)
                        表意=(0x2E80<=码<=0x9FFF or 0xAC00<=码<=0xD7AF
                            or 0xF900<=码<=0xFAFF or 0x20000<=码<=0x3FFFF)
                        权重=200 if 表意 or 字符类别(字符)[0]=='N' else 70
                    elif 字符=='、' or 字符=='：':
                        权重=150
                    elif not 朗读分段工具.停顿(字符,片段下一):
                        权重=0
                    else:
                        权重=300 if 字符 in 强停顿符 else 150
                    合计毫秒=合计毫秒+权重
                    片段序号=片段序号+1
                单元表.append({
                    '起点':片.起点,
                    '终点':片.终点,
                    '毫秒':合计毫秒,
                    '尾巴':尾巴,
                    '可读':any(朗读分段工具.可读(字符) for 字符 in 片段),
                })
        合计=0
        for 单元 in 单元表:
            合计=合计+单元['毫秒']
        之后=[False]*len(单元表)
        后面有=False
        序号=len(单元表)-1
        while 序号>=0:
            之后[序号]=后面有
            后面有=后面有 or 单元表[序号]['可读']
            序号=序号-1
        段表=[]
        起点=0
        终点=0
        毫秒=0
        已花=0
        可读=False
        for 序,单元 in enumerate(单元表):
            已花=已花+单元['毫秒']
            if not 可读 and not 单元['可读']:
                起点=单元['终点']
                continue
            可读=True
            毫秒=毫秒+单元['毫秒']
            if 单元['可读']:
                终点=单元['终点']
            下一=单元表[序+1] if 序+1<len(单元表) else None
            if 下一 is None or not 之后[序]:
                continue
            满=下一['终点']-起点>规则.最大码元
            到期=(毫秒>=规则.目标毫秒 and 合计-已花>规则.目标毫秒/2
                and (单元['尾巴']=='strong'
                    or 毫秒>=规则.目标毫秒*(1.5 if 单元['尾巴']=='weak' else 2)))
            if not 满 and not 到期:
                continue
            段表.append(文本范围(起点,单元['终点']))
            起点=单元['终点']
            毫秒=0
            可读=False
        if 可读:
            段表.append(文本范围(起点,终点))
        return 段表
