import XCTest
import SwiftTreeSitter
import TreeSitterRattle

final class TreeSitterRattleTests: XCTestCase {
    func testCanLoadGrammar() throws {
        let parser = Parser()
        let language = Language(language: tree_sitter_rattle())
        XCTAssertNoThrow(try parser.setLanguage(language),
                         "Error loading Rattle grammar")
    }
}
