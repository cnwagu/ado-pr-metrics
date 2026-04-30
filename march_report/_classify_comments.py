"""
Classify all reviewer comments from comments.json into categories.
Output: report/classified-comments.json

Categories:
  nitpick_style       - Style / standard items: formatting, naming, headers, coding standards
  minor_suggestion    - Small improvements that don't affect correctness
  significant_issue   - Logic errors, bugs, missing functionality, architectural problems
  clarification       - Questions or requests for explanation, not actual change requests
"""
import json

data = json.load(open(r"report/comments.json", "r", encoding="utf-8"))
human = [c for c in data if c["reviewer_name"] != "Azure Pipelines Test Service"]

# Classify by sequential index [0]-[284] matching the dump order
CLASSIFICATIONS: list[str] = [
    # --- PR 3756: Handpiece assignment rules diagram ---
    # [0] Handpiece Handler won't handle this - diagram shows wrong component
    "significant_issue",
    # [1] Illuminated air turbine config already stored in same memory block
    "significant_issue",
    # [2] Conditional behavior doesn't match code - diagram or code needs changed
    "significant_issue",
    # [3] Adding task to PBI about Bien Air configuration
    "significant_issue",
    # [4] Duplicate of [2] - conditionals issue
    "significant_issue",
    # [5] Bien Air config already stored in same memory block
    "significant_issue",
    # [6] Inconsistent verbiage "Processing" vs "Accepting"
    "nitpick_style",

    # --- PR 3775: System test steps ---
    # [7] Test steps should verify MAS standby scenarios for handpieces
    "significant_issue",
    # [8] MAS ON handpieces should operate normally
    "significant_issue",
    # [9] Test steps missing MAS standby CAN error verification
    "significant_issue",
    # [10] Duplicate of [8]
    "significant_issue",
    # [11] Want each handpiece type tested individually
    "significant_issue",
    # [12] Each dock position should be tested, verify switch status messages
    "significant_issue",
    # [13] Remove test steps 5 and 6 - SP Newtron not in scope for 0.0
    "significant_issue",
    # [14] Update the Note text for MAS behavior
    "minor_suggestion",
    # [15] Remove syringe - not controlled by Value+ Control Board
    "significant_issue",
    # [16] Add test steps for each handpiece operational verification
    "significant_issue",
    # [17] Each handpiece should be tested with MAS off
    "significant_issue",
    # [18] Remove test step
    "significant_issue",
    # [19] Test step numbering did not update after removal
    "nitpick_style",

    # --- PR 3774: Screen saver STS ---
    # [20] Concerns about AI-generated STS format consistency with other STSs
    "significant_issue",
    # [21] SRS and SAS look good, more discussion needed for STS
    "clarification",
    # [22] Want to test for each handpiece type with drawer info
    "significant_issue",
    # [23] Note: only Bien Air has drawer info for 0.0 release
    "clarification",
    # [24] Don't use MAS abbreviation, split instructions from verifications
    "nitpick_style",
    # [25] Duplicate of [24]
    "nitpick_style",
    # [26] Duplicate of [24]
    "nitpick_style",
    # [27] Duplicate of [24]
    "nitpick_style",

    # --- PR 3779: Test step ordering ---
    # [28] Row predecessor logic wrong - duplicates in column
    "significant_issue",
    # [29] First test anchor row predecessor should point to row 10
    "significant_issue",

    # --- PR 3776: SDS document for MAS ---
    # [30] Too many lines for single feature, should be one subsystem-level line
    "significant_issue",
    # [31] Control board is not a subsystem, it's a component
    "significant_issue",
    # [32] Same as above
    "significant_issue",
    # [33] Same as above
    "significant_issue",
    # [34] Display is not a subsystem, it's a component
    "significant_issue",
    # [35] Same as above
    "significant_issue",
    # [36] Not a bad note, typically don't reference SRS but nice addition
    "minor_suggestion",
    # [37] Satisfactory, wait for other reviewers
    "clarification",
    # [38] Check diagram accuracy with Display developer
    "clarification",
    # [39] Unsure about toasts - asking if in scope for 0.0
    "clarification",

    # --- PR 3777: Invalid handpiece SDS ---
    # [40] Be less specific at subsystem level, don't reference control/interface
    "significant_issue",
    # [41] Satisfactory, wait for approval
    "clarification",

    # --- PR 3768: Test steps requirements ordering ---
    # [42] Missing requirement IDs in functional test descriptions
    "significant_issue",
    # [43] Continue with changes for SSYS-1508
    "minor_suggestion",
    # [44] Requirements in wrong order, should follow SRS order
    "significant_issue",
    # [45] Split dock config into own test steps, add valid configurations
    "significant_issue",
    # [46] Where is this verified in SSYS-247?
    "significant_issue",
    # [47] Where/how is requirement verified? Which test steps?
    "significant_issue",
    # [48] SSYS-1495 is not in scope for Release 0.0
    "significant_issue",
    # [49] SSYS-1497 is not in scope for Release 0.0
    "significant_issue",
    # [50] Approving knowing PRRs will be cleaned up later
    "clarification",

    # --- PR 3751: CAN messages STS ---
    # [51] Appears correct, confirmed right sheet
    "clarification",
    # [52] Correct, formatting hard to see but shows test sequences
    "clarification",
    # [53] Questioning why page needs changed, asking for context
    "clarification",
    # [54] Purpose is to list CAN messages for testers
    "clarification",
    # [55] Thank you for context, confirmed correct
    "clarification",
    # [56] Review test steps to determine FF vs 21
    "significant_issue",
    # [57] AI is correct based on test steps
    "clarification",

    # --- PR 3749: SDS document dock position ---
    # [58] Not related to Syringe section, should be Dock Position
    "significant_issue",
    # [59] Not related to MAS section, should be Dock Position
    "significant_issue",
    # [60] Changes aren't wrong but weren't necessary
    "minor_suggestion",
    # [61] Agreeing changes weren't necessary, "small win for AI"
    "minor_suggestion",
    # [62] Don't allow AI to change section numbering - traceability
    "significant_issue",
    # [63] Dock Position additions are just reiterations of requirements, not design
    "significant_issue",

    # --- PR 3748: SAS document dock config ---
    # [64] Asking why specific CAN message called out
    "clarification",
    # [65] Already updated for Dock Position slice, please remove
    "significant_issue",
    # [66] Agree, put wording back the way it was
    "significant_issue",
    # [67] Same as above, does this need to be called out?
    "clarification",
    # [68] Duplicate - already updated, remove
    "significant_issue",
    # [69] Agree, put wording back
    "significant_issue",
    # [70] Is this not already covered under section 3.1.3.7?
    "clarification",
    # [71] Means 3.1.3.6, line could likely be removed
    "significant_issue",
    # [72] No changes needed to this document for dock config
    "significant_issue",
    # [73] Too specific for this level, section 2.2.2.1 already covers it
    "significant_issue",
    # [74] Agree, remove this line
    "significant_issue",
    # [75] Should skill include 081-10036-02 as example?
    "minor_suggestion",

    # --- PR 3760: Handpiece assignment diagram ---
    # [76] V+ broadcasts reception status regardless of config change
    "significant_issue",
    # [77] Missing validation block for dock config validity checks
    "significant_issue",
    # [78] Checks apply to serial and CAN, with exceptions for serial
    "significant_issue",

    # --- PR 3746: Switch status SDS ---
    # [79] Three additions could be consolidated into one line
    "significant_issue",
    # [80] Document already updated by other teams, changes not necessary
    "significant_issue",

    # --- PR 3747: SAS document MAS ---
    # [81] Should be more generic, too much detail at this level
    "significant_issue",
    # [82] Unnecessary AI embellishment
    "significant_issue",
    # [83] Verify SRS IDs are associated appropriately
    "significant_issue",
    # [84] 081-10018 requirements not needed in this document
    "significant_issue",
    # [85] AI embellishment not needed
    "significant_issue",
    # [86] Too much detail again
    "significant_issue",
    # [87] Document already reviewed, changes not necessary unless desired
    "significant_issue",

    # --- PR 3720: Unit test setup CppUTest ---
    # [88] Don't stub actual files unless needed for HW interaction
    "significant_issue",
    # [89] Same - don't stub actual files
    "significant_issue",
    # [90] Same - don't stub actual files
    "significant_issue",
    # [91] Items in stub don't belong - defined in wrong file
    "significant_issue",
    # [92] Stub doesn't match actual file definition
    "significant_issue",
    # [93] Defined in wrong file (PlatformMessagesApi.h)
    "significant_issue",
    # [94] Deciding on repo structure, want alignment on setup
    "significant_issue",
    # [95] Pipeline files should be with pipeline repo
    "significant_issue",
    # [96] Folder should be "Pipelines", want structure before merge to develop
    "significant_issue",
    # [97] Question not addressed in commit
    "significant_issue",
    # [98] Should this be within the pipeline?
    "clarification",
    # [99] Need to update app build to exclude test folders/files
    "significant_issue",
    # [100] Comment doesn't match what's installed below, update it
    "nitpick_style",
    # [101] PR trigger should be on feature branch, not develop
    "significant_issue",
    # [102] Was the feature/* branch policy changed?
    "clarification",
    # [103] Need specific tag for API compatibility
    "significant_issue",
    # [104] How will we remember to change when API changes?
    "clarification",
    # [105] Update folder structure before merging to develop
    "significant_issue",
    # [106] File naming convention - ConfigurationContainer_Test
    "nitpick_style",
    # [107] Entire Makefile needs updated with folder structure/naming
    "significant_issue",
    # [108] No spacing between brackets in test names
    "nitpick_style",
    # [109] README versions must match SVD, not "or newer", per IEC 62304
    "significant_issue",
    # [110] Why are legacy items included? Curious how info got pulled in
    "clarification",
    # [111] We use PEmicro not J-Link/Segger, SVD is source of truth
    "minor_suggestion",
    # [112] Local project paths should be C:\DevOps\NGO\[repo]
    "nitpick_style",
    # [113] Path still not changed to standard
    "nitpick_style",
    # [114] For host versions don't matter, for target they do
    "clarification",
    # [115] Legacy info removed above but missed here and below
    "nitpick_style",
    # [116] Follow coding standard - file headers, function headers, naming
    "significant_issue",
    # [117] Change -std=c11 to -std=gnu11 to match actual application build
    "significant_issue",
    # [118] Function header blocks need detailed descriptions per standard
    "nitpick_style",
    # [119] Swap @return and detailed description order in header
    "nitpick_style",
    # [120] Versions should match application version 00.02.02
    "nitpick_style",

    # --- PR 3856: Handpiece handler code + unit tests ---
    # [121] Add author to file header
    "nitpick_style",
    # [122] Question about STATIC scope identifier stripping for unit tests
    "clarification",
    # [123] Nevermind, found explanation, resolved
    "clarification",
    # [124] Add Author to file header
    "nitpick_style",
    # [125] Add Author to file header
    "nitpick_style",
    # [126] Add Author to file header
    "nitpick_style",
    # [127] Coding standard - single line author list?
    "clarification",
    # [128] Function logic swapped between Reset stubs
    "significant_issue",
    # [129] AI didn't understand comment - wrong rename of function
    "significant_issue",
    # [130] Wrong destination branch for merge
    "significant_issue",
    # [131] What is this added code for? Needs commenting/justification
    "significant_issue",
    # [132] Indentation in file header change log doesn't match standard
    "nitpick_style",

    # --- PR 3843: MAS unit tests ---
    # [133] Missing header block update from previous PR
    "nitpick_style",
    # [134] Missing Product In Use Status requirements verification
    "significant_issue",
    # [135] File missing coding standard elements
    "nitpick_style",
    # [136] Will skill still produce accurate results for previous slices?
    "clarification",
    # [137] Missing test vectors for parameter conditions (null, min/max)
    "significant_issue",
    # [138] Needs to include Function Code 99
    "significant_issue",
    # [139] Does LoadFuncCode0099Data function need called out?
    "clarification",
    # [140] Needs to include Function Code 99
    "significant_issue",
    # [141] Does LoadFuncCode0099Data function need called out?
    "clarification",
    # [142] Wrong test file referenced - needs correct function name
    "significant_issue",
    # [143] Missing function header blocks per coding standard
    "nitpick_style",
    # [144] Only added headers for half the file, needs all functions/tests
    "significant_issue",
    # [145] Comments from previous PR3819 were not addressed
    "significant_issue",
    # [146] File header block needs updated since file was changed
    "nitpick_style",
    # [147] Missing detailed descriptions in header blocks
    "nitpick_style",
    # [148] Missing detailed description in function header block
    "nitpick_style",
    # [149] Parameter naming doesn't follow coding standard (eInterrupt -> heInterrupt)
    "nitpick_style",
    # [150] GPIO_Type collisions will produce inaccurate test results
    "significant_issue",
    # [151] Works but overly complicated for what it achieves
    "minor_suggestion",
    # [152] Need array bounds protection for PinIndex
    "significant_issue",
    # [153] Previous PR comment not addressed - confusing variable naming
    "significant_issue",
    # [154] Wrong define used for comparison (GPIO level vs counter value)
    "significant_issue",
    # [155] Wrong define used for comparison (GPIO level vs flags)
    "significant_issue",
    # [156] Missing test case for negative path (function not executed)
    "significant_issue",
    # [157] Testing wrong function (HP0 instead of MAS focus)
    "significant_issue",
    # [158] Update tests to fully cover all input/output possibilities
    "significant_issue",
    # [159] Not really testing - set and clear without intermediate check
    "significant_issue",
    # [160] Variable naming should follow coding standard
    "nitpick_style",
    # [161] Variable naming should follow coding standard
    "nitpick_style",
    # [162] TEST_GROUP should be per function for proper grouping/coverage
    "significant_issue",
    # [163] Incorrect variable prefix per coding standard
    "nitpick_style",
    # [164] Missing detailed description in function headers
    "nitpick_style",
    # [165] Test group should be per function
    "significant_issue",
    # [166] Missing tests for MMCanMsgHndlr_Initialize
    "significant_issue",
    # [167] Missing tests for MMCanMsgHndlr_Update
    "significant_issue",
    # [168] Test case missing for SendMsgFuncCode0009
    "significant_issue",
    # [169] pGpio should be pkGpio per coding standard
    "nitpick_style",
    # [170] TEST_GROUP should be per function
    "significant_issue",
    # [171] GetAirTransducer and GetCANselect should be separate test cases
    "significant_issue",

    # --- PR 3819: InputHandler unit tests ---
    # [172] Why stub file from another repo that doesn't need stubbing?
    "significant_issue",
    # [173] Changed file needs change log update and author
    "nitpick_style",
    # [174] Changed file needs change log update and author
    "nitpick_style",
    # [175] Should explicitly include all utilized header files
    "significant_issue",
    # [176] Variable type doesn't follow MidmarkTypedefs.h
    "significant_issue",
    # [177] Header block doesn't match function declaration parameters
    "significant_issue",
    # [178] Missing detailed description in all function headers
    "nitpick_style",
    # [179] Duplicate header block should not appear
    "significant_issue",
    # [180] What is DOD for unit tests? 100% line and branch coverage?
    "clarification",
    # [181] CAN message is sent automatically, not requested - wrong description
    "significant_issue",
    # [182] Variable may not reset properly between tests
    "significant_issue",
    # [183] No issues with this iteration
    "clarification",
    # [184] Need ability to set non-OK CAN status for conditional paths
    "significant_issue",
    # [185] Missing return value check for PARAM_RANGE status
    "significant_issue",
    # [186] Missing test for tbSwitchStatusPendingSend conditional
    "significant_issue",
    # [187] Function header block description is wrong/outdated
    "significant_issue",
    # [188] Expected value relies on coincidental bit position, fragile
    "significant_issue",
    # [189] All aspects of vertical slice need testing (HW, CAN handlers etc.)
    "significant_issue",
    # [190] Functions only covered incidentally, need explicit unit tests
    "significant_issue",
    # [191] PR says it covers in-use status but tests don't include it
    "significant_issue",
    # [192] Missing author name in file header
    "nitpick_style",
    # [193] File missing coding standard elements
    "nitpick_style",
    # [194] File header shouldn't be slice-specific, should be generic
    "nitpick_style",
    # [195] File missing coding standard elements
    "nitpick_style",
    # [196] Magic numbers should be defined constants
    "nitpick_style",
    # [197] Variable names too similar and confusing
    "nitpick_style",
    # [198] TEST_GROUP testing several functions, need explicit individual tests
    "significant_issue",
    # [199] Not really testing - set then clear without intermediate check
    "significant_issue",
    # [200] File missing coding standard elements
    "nitpick_style",
    # [201] File header shouldn't be slice-specific
    "nitpick_style",
    # [202] File missing coding standard elements
    "nitpick_style",

    # --- PR 3804: InputHandler test fixes ---
    # [203] Type name was removed in v00.02.01, AI using outdated code
    "significant_issue",
    # [204] Concerning what version of code AI is using
    "significant_issue",
    # [205] Makefile had static list, new test file wasn't compiled by CI
    "significant_issue",
    # [206] Explanation of CI gap and Makefile fix
    "significant_issue",
    # [207] Function parameter changed from status pointer to void, fix all refs
    "significant_issue",
    # [208] Rebase issues - defines/params not updated in test files
    "significant_issue",
    # [209] Header blocks need improvement like ConfigurationContainer_Test
    "nitpick_style",

    # --- PR 3797: InputHandler initial test files ---
    # [210] Wrong folder structure for new test files
    "significant_issue",
    # [211] Wrong file names for test files
    "significant_issue",
    # [212] Needs to use Micah's coding standard skills
    "nitpick_style",
    # [213] Same - needs coding standard skills
    "nitpick_style",
    # [214] Should not stub readily available library functions
    "significant_issue",
    # [215] Should merge to MAS feature branch, not develop
    "significant_issue",

    # --- PR 3718: Pipeline + unit test setup ---
    # [216] Pipeline yaml should go in dedicated Pipelines repo
    "significant_issue",
    # [217] Keep pipeline files with pipeline repo
    "significant_issue",
    # [218] Should this be within the pipeline?
    "clarification",
    # [219] Same comments as CppUTest PR on stubs and organization
    "significant_issue",

    # --- PR 3815: Display QML + HIL tests ---
    # [220] Update file headers with author and change history
    "nitpick_style",
    # [221] Inconsistent use of id/objectName/hilId across files
    "significant_issue",
    # [222] sync calls removed - add back after cp for data assurance
    "significant_issue",
    # [223] Can scripts have file headers and explanations?
    "nitpick_style",
    # [224] Deferring Squish review to David's expertise
    "clarification",

    # --- PR 3842: Display unit tests MAS ---
    # [225] Is Main_Test.qml called automatically or needs explicit call?
    "clarification",
    # [226] Confusing - is this a test or a helper function? Naming issue
    "significant_issue",
    # [227] Full name required in author section (all file headers)
    "nitpick_style",
    # [228] Full name required in author section
    "nitpick_style",
    # [229] Full name required in author section
    "nitpick_style",
    # [230] Missing function headers on static/global functions
    "nitpick_style",
    # [231] Missing function headers with parameter descriptions
    "nitpick_style",
    # [232] File needs full complement of file and function headers
    "nitpick_style",
    # [233] File needs full complement of file and function headers
    "nitpick_style",
    # [234] Missing function headers with parameter descriptions
    "nitpick_style",
    # [235] Is there a reason setIsRaised(true) isn't called?
    "clarification",
    # [236] Wrong function name - raiseScreenSaver not turnOnScreenSaver
    "clarification",
    # [237] Function headers still lacking content
    "nitpick_style",
    # [238] Function headers still lacking content
    "nitpick_style",
    # [239] Prefer constructors at top of file (not required)
    "minor_suggestion",
    # [240] Many constructors not at top of file
    "minor_suggestion",
    # [241] Why are unrelated handlers (firmware, clearmemory) included in MAS PR?
    "significant_issue",

    # --- PR 3762: Display chairandlight + QML unit tests ---
    # [242] Type cast is uint8 matching parameter type
    "clarification",
    # [243] Type cast uint32 doesn't match parameter type (quint8)
    "significant_issue",
    # [244] Because toUInt() returns uint32
    "clarification",
    # [245] Type is quint8
    "clarification",
    # [246] Inconsistent approach to spy connection timing
    "minor_suggestion",
    # [247] Only happy path tested, no edge cases (255, 256)
    "significant_issue",
    # [248] Missing null check that exists in previous function
    "significant_issue",
    # [249] Add comments describing what's being tested and purpose
    "nitpick_style",
    # [250] Would like comments for understanding AI thinking in tests
    "nitpick_style",
    # [251] File headers need author when file changes
    "nitpick_style",
    # [252] Change history needs updated by author
    "nitpick_style",
    # [253] Pipeline triggers post-merge not on PR - should catch failures before merge
    "significant_issue",
    # [254] Folder structure change may need qtcreator build settings update
    "clarification",
    # [255] Remote signing bat likely not needed anymore, remove later
    "minor_suggestion",
    # [256] Remote signing yml likely not needed anymore, remove later
    "minor_suggestion",
    # [257] Set version for all unit test files to 00.03.11
    "nitpick_style",
    # [258] Set version for all unit test files to 00.03.11
    "nitpick_style",
    # [259] Set version for all unit test files to 00.03.11
    "nitpick_style",

    # --- PR 3823: SwitchStatus unit tests ---
    # [260] Code changes need to be in Bhagesh's PR, not this one
    "significant_issue",
    # [261] Scope concern - why only SwitchStatus not full signal path?
    "significant_issue",
    # [262] Second variable is exact copy of first, redundant
    "significant_issue",

    # --- PR 3824: Main_Test.qml MAS Display tests ---
    # [263] Missing file history section
    "nitpick_style",
    # [264] Missing function headers
    "nitpick_style",
    # [265] File history should be updated since file changed
    "nitpick_style",
    # [266] Change history update needed
    "nitpick_style",
    # [267] Should we test toasts? Functionality is stubbed out
    "clarification",
    # [268] Is this testing enough of the signal path from MessageHandler?
    "clarification",
    # [269] Missing test for backlight 0% call
    "significant_issue",
    # [270] Good idea for base state init, why don't tests call it?
    "significant_issue",
    # [271] Should be set to false first to verify toggle actually happened
    "significant_issue",
    # [272] Should check the brightness file path, not just the value
    "significant_issue",
    # [273] Both values should be set to true before test to verify change
    "significant_issue",
    # [274] Should method name match pattern of similar method above?
    "clarification",

    # --- PR 3825: MAS OFF screen saver unit tests ---
    # [275] Don't implement tests on code still on active PR
    "significant_issue",
    # [276] Pipeline runs show wrong test results
    "significant_issue",
    # [277] Hard to have 3 PRs for same slice - merge correctness concern
    "significant_issue",
    # [278] Test in wrong section, named incorrectly, already covered elsewhere
    "significant_issue",
    # [279] Should be named as init function for consistency
    "minor_suggestion",
    # [280] Call check appears out of date with latest code changes
    "significant_issue",
    # [281] Should check file path written to, not just the value
    "significant_issue",
    # [282] Missing test case for isOffScreenLoaded = false code path
    "significant_issue",
    # [283] No version history entries for initial release
    "nitpick_style",
    # [284] No version history entries for initial release
    "nitpick_style",
]

assert len(CLASSIFICATIONS) == len(human), (
    f"Mismatch: {len(CLASSIFICATIONS)} classifications vs {len(human)} comments"
)

# Build the classified output
classified = []
for i, c in enumerate(human):
    classified.append({
        "pr_id": c["pr_id"],
        "pr_title": c["pr_title"],
        "comment_id": c["comment_id"],
        "reviewer_name": c["reviewer_name"],
        "content": c["content"],
        "file_path": c["file_path"],
        "thread_context": c["thread_context"],
        "category": CLASSIFICATIONS[i],
    })

output = {"comments": classified}

with open("report/classified-comments.json", "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)

from collections import Counter
counts = Counter(c["category"] for c in classified)
total = len(classified)
print(f"Classified {total} comments:")
for cat in ["significant_issue", "nitpick_style", "minor_suggestion", "clarification"]:
    n = counts.get(cat, 0)
    pct = 100.0 * n / total if total > 0 else 0
    print(f"  {cat}: {n} ({pct:.1f}%)")
