from __future__ import annotations

__all__=['波形工具']

class 波形工具:
    '规范 16 kHz 单声道 PCM16 WAV 的字节读取与校验'
    @staticmethod
    def 读取无符号32(数据:bytes,偏移:int)->int:
        '小端 4 字节'
        return int.from_bytes(数据[偏移:偏移+4],'little')

    @staticmethod
    def 读取无符号16(数据:bytes,偏移:int)->int:
        '小端 2 字节'
        return int.from_bytes(数据[偏移:偏移+2],'little')

    @staticmethod
    def 读取ascii(数据:bytes,起:int,止:int)->str:
        '固定区间 ASCII'
        return bytes(数据[起:止]).decode('ascii')

    @staticmethod
    def 校验波形(音频:object,最长秒:int|float)->float:
        '读规范 16 kHz 单声道 PCM16 WAV，长度不一致则拒绝'
        数据=bytes(音频)
        if (
            len(数据)<46
            or 波形工具.读取ascii(数据,0,4)!='RIFF'
            or 波形工具.读取ascii(数据,8,12)!='WAVE'
            or 波形工具.读取ascii(数据,12,16)!='fmt '
            or 波形工具.读取无符号32(数据,16)!=16
            or 波形工具.读取无符号16(数据,20)!=1
            or 波形工具.读取无符号16(数据,22)!=1
            or 波形工具.读取无符号32(数据,24)!=16000
            or 波形工具.读取无符号32(数据,28)!=32000
            or 波形工具.读取无符号16(数据,32)!=2
            or 波形工具.读取无符号16(数据,34)!=16
            or 波形工具.读取ascii(数据,36,40)!='data'
            or 波形工具.读取无符号32(数据,4)!=len(数据)-8
            or 波形工具.读取无符号32(数据,40)!=len(数据)-44
            or (len(数据)-44)%2!=0
        ):
            raise RuntimeError('音频必须是规范的 16 kHz 单声道 PCM16 WAV 录音')
        秒=(len(数据)-44)/32000
        if 秒>最长秒:
            raise RuntimeError(f'Audio exceeds {最长秒} seconds')
        return 秒
