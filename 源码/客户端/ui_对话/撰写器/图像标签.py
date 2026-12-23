'会话输入流程拥有的附件说明'
from __future__ import annotations

__all__=['图像标签工具']


class 图像标签工具:
    '图片相关文案的纯操作'

    @staticmethod
    def 大小文本(字节数:int|float)->str:
        '字节数写成用户看见的兆字节，如 10MB、2.5MB'
        兆=字节数/(1024*1024)
        if 兆==int(兆):
            return str(int(兆))+'MB'
        return ('%.1f'%兆)+'MB'

