from __future__ import annotations
lazy import base64

__all__=['工作线程源','创建pdf二进制数据工厂']
工作线程源=''#构建内联；空表示未打包


def 创建pdf二进制数据工厂(资源:dict|None=None)->object:
    '资源为 kind 到 filename 的 base64。无网络回退，缺省空表'
    表=资源 if 资源 is not None else {}

    class 二进制数据工厂:
        'PDF.js BinaryDataFactory 形'

        def fetch(自身,请求:dict)->bytes:
            '按种类与文件名取独立字节。请求为 dict：kind / filename'
            种类=请求['kind']
            文件名=请求['filename']
            文件表=表[种类] if 种类 in 表 else {}
            if 文件名 not in 文件表:#未打包
                raise LookupError('PDF.js 资源未打包: '+种类+'/'+文件名)
            return base64.b64decode(文件表[文件名])

    return 二进制数据工厂
