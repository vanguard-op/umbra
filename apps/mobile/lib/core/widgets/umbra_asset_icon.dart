import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

/// The cells the bundled icon sheet draws, left to right.
///
/// The sheet is 120x24 with five 24-pixel cells (`assets/icon-set/set.svg`,
/// `branding.md` Iconography Direction). Keeping the sheet order as an enum
/// makes the clipped cell explicit at the call site.
enum UmbraSheetCell { home, conversations, friends, activity, settings }

const String _iconSheetAsset = 'assets/icon-set/set.svg';
const String _brandMasterAsset = 'assets/brand/master.svg';
const String _brandDarkAsset = 'assets/brand/dark.svg';

/// One cell of the custom icon sheet, tinted with a token colour.
///
/// The whole sheet is laid out at full width inside a clipped box and shifted
/// left by [cell]'s index, so the requested 24-pixel cell fills [size]. The source
/// SVG is single-colour and transparent, which is what lets `srcIn` carry the
/// token colour without redrawing the asset.
class UmbraSheetIcon extends StatelessWidget {
  const UmbraSheetIcon({
    super.key,
    required this.cell,
    required this.size,
    required this.color,
    this.semanticsLabel,
  });

  final UmbraSheetCell cell;
  final double size;
  final Color color;
  final String? semanticsLabel;

  @override
  Widget build(BuildContext context) {
    final sheetWidth = size * UmbraSheetCell.values.length;
    return SizedBox(
      width: size,
      height: size,
      child: Stack(
        clipBehavior: Clip.hardEdge,
        children: [
          Positioned(
            left: -size * cell.index,
            top: 0,
            width: sheetWidth,
            height: size,
            child: SvgPicture.asset(
              _iconSheetAsset,
              width: sheetWidth,
              height: size,
              fit: BoxFit.fill,
              colorFilter: ColorFilter.mode(color, BlendMode.srcIn),
              semanticsLabel: semanticsLabel,
              excludeFromSemantics: semanticsLabel == null,
            ),
          ),
        ],
      ),
    );
  }
}

/// The brand mark, drawn from the ledger's master or dark SVG.
///
/// The light and dark files carry their own fill so the mark keeps its intended
/// contrast against the paper canvas in either theme; the widget only chooses
/// which bundled asset to show.
class UmbraBrandMark extends StatelessWidget {
  const UmbraBrandMark({super.key, required this.size, this.semanticsLabel});

  final double size;
  final String? semanticsLabel;

  @override
  Widget build(BuildContext context) {
    final asset = Theme.of(context).brightness == Brightness.dark
        ? _brandDarkAsset
        : _brandMasterAsset;
    return SvgPicture.asset(
      asset,
      width: size,
      height: size,
      semanticsLabel: semanticsLabel,
      excludeFromSemantics: semanticsLabel == null,
    );
  }
}
