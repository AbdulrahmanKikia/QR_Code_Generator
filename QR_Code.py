import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers import (
    SquareModuleDrawer,
    CircleModuleDrawer,
    RoundedModuleDrawer,
    HorizontalBarsDrawer,
    VerticalBarsDrawer
)
from qrcode.image.styles.colormasks import (
    SolidFillColorMask,
    RadialGradiantColorMask,
    SquareGradiantColorMask,
    HorizontalGradiantColorMask,
    VerticalGradiantColorMask
)
from PIL import Image

class QRGenerator:
    def __init__(self):
        self.module_drawers = {
            'square': SquareModuleDrawer(),
            'circle': CircleModuleDrawer(),
            'rounded': RoundedModuleDrawer(),
            'horizontal': HorizontalBarsDrawer(),
            'vertical': VerticalBarsDrawer()
        }

        self.gradient_masks = {
            'radial': RadialGradiantColorMask,
            'square': SquareGradiantColorMask,
            'horizontal': HorizontalGradiantColorMask,
            'vertical': VerticalGradiantColorMask
        }

    def simple(
        self,
        data: str,
        output_path: str = None,
        version: int = 1,
        error_correction: int = qrcode.constants.ERROR_CORRECT_M,
        box_size: int = 10,
        border: int = 4,
        fill_color: str = "black",
        back_color: str = "white",
        image_format: str = "PNG"
    ) -> Image.Image:
        """Generate a standard QR code"""
        qr = qrcode.QRCode(
            version=version,
            error_correction=error_correction,
            box_size=box_size,
            border=border,
        )
        qr.add_data(data)
        qr.make(fit=True)

        img = qr.make_image(
            fill_color=fill_color,
            back_color=back_color
        )

        if output_path:
            img.save(output_path, format=image_format)

        return img

        
generator = QRGenerator()

#link = input("Enter the link: ")
# Simple QR
# generator.simple(
#     data=link,
#     output_path="basic.png",
#     fill_color="black",
#     back_color="#f0f0f0"
# )