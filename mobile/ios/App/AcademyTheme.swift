import UIKit

/// The existing Learning Studio palette, scoped to the native iOS target.
enum AcademyTheme {
    private static func color(_ dark: UInt32, _ light: UInt32) -> UIColor {
        UIColor { traits in
            let rgb = traits.userInterfaceStyle == .dark ? dark : light
            return UIColor(red: CGFloat((rgb >> 16) & 255) / 255,
                           green: CGFloat((rgb >> 8) & 255) / 255,
                           blue: CGFloat(rgb & 255) / 255, alpha: 1)
        }
    }
    static let background = color(0x111315, 0xf7f7f5)
    static let card = color(0x171a1b, 0xffffff)
    static let soft = color(0x222729, 0xefefeb)
    static let ink = color(0xf5f5f5, 0x242424)
    static let muted = color(0xb8c1c4, 0x595b59)
    static let border = color(0x363c3d, 0xdcdeda)
    static let accent = color(0xf2b24a, 0x9a5b00)
    static let accentInk = color(0x171a1b, 0xffffff)
    static let code = color(0x0c0e0f, 0xefefeb)

    static func install() {
        UITableView.appearance().backgroundColor = background
        UITableView.appearance().separatorColor = border
        UITableViewCell.appearance().backgroundColor = card
        UIRefreshControl.appearance().tintColor = accent
    }

    static func cardBackground() -> UIBackgroundConfiguration {
        var configuration = UIBackgroundConfiguration.clear()
        configuration.backgroundColor = card
        configuration.cornerRadius = 12
        configuration.strokeColor = border
        configuration.strokeWidth = 1
        return configuration
    }

    static func label(_ text: String, style: UIFont.TextStyle = .body, muted: Bool = false) -> UILabel {
        let label = UILabel()
        label.text = text
        label.font = .preferredFont(forTextStyle: style)
        label.adjustsFontForContentSizeCategory = true
        label.textColor = muted ? self.muted : ink
        label.numberOfLines = 0
        return label
    }

    static func eyebrow(_ text: String) -> UILabel {
        let label = self.label(text.uppercased(), style: .caption1)
        label.font = UIFontMetrics(forTextStyle: .caption1).scaledFont(for: .systemFont(ofSize: 11, weight: .bold))
        label.textColor = accent
        label.attributedText = NSAttributedString(string: text.uppercased(), attributes: [.kern: 1.7])
        return label
    }

    static func button(_ title: String, image: String? = nil, primary: Bool = false,
                       action: @escaping () -> Void) -> UIButton {
        var configuration = primary ? UIButton.Configuration.filled() : UIButton.Configuration.plain()
        configuration.title = title
        configuration.image = image.flatMap { UIImage(systemName: $0) }
        configuration.imagePadding = 10
        configuration.imagePlacement = .trailing
        configuration.baseForegroundColor = primary ? accentInk : ink
        configuration.baseBackgroundColor = primary ? accent : .clear
        configuration.background.cornerRadius = 9
        configuration.titleLineBreakMode = .byWordWrapping
        configuration.contentInsets = NSDirectionalEdgeInsets(top: 14, leading: primary ? 18 : 0,
                                                               bottom: 14, trailing: primary ? 18 : 0)
        configuration.titleTextAttributesTransformer = UIConfigurationTextAttributesTransformer { incoming in
            var outgoing = incoming
            outgoing.font = UIFont.preferredFont(forTextStyle: .headline)
            return outgoing
        }
        return UIButton(configuration: configuration, primaryAction: UIAction { _ in action() })
    }
}
