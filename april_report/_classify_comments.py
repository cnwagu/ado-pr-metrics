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

# Classify by sequential index [0]-[350] matching the filtered dump order
CLASSIFICATIONS: list[str] = [
    # --- PR 3993: PBI #15171: Light Controls SAS Update (081-10018-02 + 081-10036-02) ?... ---
    # [0] I see it added the SSYS-ID's at the end, however this isn't consistent with the rest of the d...
    "nitpick_style",

    # [1] This is too specific for the SAS. We don't include how errors are generated at this level, so...
    "significant_issue",

    # [2] This is too specific for the SAS. We don't include when and where to send reception statuses...
    "significant_issue",

    # [3] This appears to have already been covered in the old text for 2.2.1.3: "Toggle a Midmark ligh...
    "significant_issue",

    # [4] This line gets into a lot of unnecessary detail at this level. Specifically, it is implied th...
    "minor_suggestion",

    # --- PR 3958: PBI #15170: Light Controls STS Update (081-10018-04 + 081-10036-04) ?... ---
    # [5] I'm not sure how David is handling these performance requirements, but the Display is not a R...
    "significant_issue",

    # [6] Definition?
    "clarification",

    # [7] I would run this past David, since this will eventually be integrated into one big STS and th...
    "minor_suggestion",

    # [8] What does this look like (at the hexadecimal level)?
    "clarification",

    # [9] Where are the other steps
    "significant_issue",

    # [10] Usually try to avoid referencing/performing test steps from another requirement as if these s...
    "significant_issue",

    # [11] Change the target of this PR. We must merge into a feature branch rather than directly to main
    "significant_issue",

    # --- PR 3957: PBI #15172: Light Controls SDS Update (081-10018-03 + 081-10036-03) ?... ---
    # [12] I need your assistance viewing this. I tried loading this into VS Code with plantUML extensio...
    "clarification",

    # [13] Thank you very much. I ended up getting my VS Code working properly and was able to generate...
    "clarification",

    # [14] Why are we still referencing the png? After edits are made the png and reference within .md s...
    "minor_suggestion",

    # [15] I'm not sure what is supposed to be here vs not, but I got my issue resolved and don't need t...
    "minor_suggestion",

    # [16] @<02820A94-16ED-61FC-B826-707A1732AD66> I am good with this, but don't want to resolve your c...
    "clarification",

    # [17] My understanding is the pngs are here as a baseline from the Visio documents. We are converti...
    "significant_issue",

    # [18] If no changes are required for the can-gui-processing diagrams, then I think all changes for...
    "significant_issue",

    # [19] Sorry for my slow startup on this one, but now I see that you have updated the sequence diagr...
    "significant_issue",

    # [20] I don't think we need this png. The pngs only come as screenshots from visio to use as a base...
    "minor_suggestion",

    # [21] This is correct, and I am good with it being a new page in the SDS. However, there is another...
    "significant_issue",

    # [22] I'm okay with option 3 this time, as the clean-up is minor and can be done with the Chair Ver...
    "significant_issue",

    # [23] Change the target of this PR. We must merge into a feature branch rather than directly to main
    "significant_issue",

    # [24] This should follow the wording of the other sections: "NGO Unit System SRS:
    "nitpick_style",

    # [25] I see it added the SSYS-ID's at the end, however this isn't consistent with the rest of the d...
    "nitpick_style",

    # --- PR 3908: Add review-bundle builder + pipeline to auto-publish zip on merge to... ---
    # [26] Why are there actual documentation changes present in this PR? Does it need rebased or merged...
    "clarification",

    # --- PR 3994: Refresh NGO Agile baselines for 081-10018, 081-10035, and 081-10036 ---
    # [27] Correct information, not meant to be in column labels though
    "nitpick_style",

    # [28] No the entire header should be here, with all changes and the columns that you had previously...
    "nitpick_style",

    # [29] Should only have on PREPARED BY in cover page
    "nitpick_style",

    # [30] Incorrect, you misinterpreted what I meant when I said it should only have one prepared by in...
    "nitpick_style",

    # [31] Blocker: Table of Contents should keep links
    "significant_issue",

    # [32] Keep Part Number and Part Name
    "minor_suggestion",

    # [33] Did not pull in the autofill name of product: UNIT VALUE PLUS DOCTORS DISPLAY APPLICATION.
    "significant_issue",

    # [34] Did not pull in the autofill name of product: UNIT VALUE PLUS DOCTORS DISPLAY APPLICATION.
    "significant_issue",

    # [35] Did not pull in the autofill name of product: UNIT VALUE PLUS DOCTORS DISPLAY APPLICATION.
    "significant_issue",

    # [36] Did not pull in the autofill name of product: UNIT VALUE PLUS DOCTORS DISPLAY APPLICATION.
    "significant_issue",

    # [37] Did not pull in the autofill name of product: UNIT VALUE PLUS DOCTORS DISPLAY APPLICATION.
    "significant_issue",

    # [38] Did not pull in the autofill name of product: UNIT VALUE PLUS DOCTORS DISPLAY APPLICATION.
    "significant_issue",

    # [39] All Software units need their section numbers kept in such as #### 2.2.1 AIR TURBINE as well...
    "nitpick_style",

    # [40] Sections need labeled.
    "nitpick_style",

    # [41] Add sections lables for SOUP, BSP and the desciption.
    "nitpick_style",

    # [42] Keep formatting that helps markdown stay readable similar to the .docx version
    "nitpick_style",

    # [43] Label Hardware Interaction with section numbers
    "nitpick_style",

    # [44] Format and label sections with the respective section number as well as subsections.
    "nitpick_style",

    # [45] Add image references to each figure
    "minor_suggestion",

    # [46] This subsection is bolded in the Word doc which I believe why it's being formatted differentl...
    "clarification",

    # [47] Never mind, the rest of the document uses this format.
    "clarification",

    # [48] I noticed for this (and all proceeding figures) do not use the naming convention of "Figure #...
    "clarification",

    # --- PR 3956: PBI #15171: Display SAS Update (081-10036-02) ? VS17 Light Controls ---
    # [49] These do not map to the USER INPUTS MESSAGE
    "significant_issue",

    # [50] I highlighted the relevant requirements when I made my comment. Not sure why that doesn't sho...
    "clarification",

    # [51] Need to add: SRS IDs associated with this unit: 10525-COMP-2666, 10525-COMP-2667 to this Soft...
    "significant_issue",

    # [52] Add 10525-COMP-2660, 10525-COMP-2661, 10525-COMP-2662, 10525-COMP-2663, 10525-COMP-2665, 1052...
    "significant_issue",

    # [53] Add 10525-COMP-2660, 10525-COMP-2661, 10525-COMP-2662, 10525-COMP-2663, 10525-COMP-2665, 1052...
    "significant_issue",

    # [54] Add 10525-COMP-2660, 10525-COMP-2661, 10525-COMP-2662, 10525-COMP-2663, 10525-COMP-2664, 1052...
    "significant_issue",

    # [55] Why doesn't this have a 2.2.65.2 section numbering?
    "clarification",

    # [56] Add 10525-COMP-2660, 10525-COMP-2661, 10525-COMP-2666, 10525-COMP-2667
    "significant_issue",

    # [57] Need a file header update
    "nitpick_style",

    # --- PR 3964: Pre-convert SDS Visio diagrams to -draft.puml (34 pages, 2 doc sets) ---
    # [58] "See Diagram_BootHandler_Boot" note is pointing to incorrect block. Should be attached to Boo...
    "minor_suggestion",

    # [59] All Data Read from EEPROM? should restart at Initialize Time Counter if no
    "significant_issue",

    # --- PR 3935: VS20: Hosted unit tests for Setting Dock Position Control (all 11 bat... ---
    # [60] Missing test case for the pucChecksum parameter being NULL/invalid. Due to the missing test c...
    "significant_issue",

    # [61] The test case NullChecksumOutputReturnsFailed tests for null pucChecksum with valid phucData
    "clarification",

    # [62] Should check that the first entry of the tuiCrcTable is still what it was initialized to
    "minor_suggestion",

    # [63] The generation of units tests I ran for this file/function included an idempotent test case a...
    "minor_suggestion",

    # [64] If tuiCrcTable was modified by any of the test cases, this will initialize to a different val...
    "significant_issue",

    # [65] In addition this should check against an actual expected result to verify it worked correctly.
    "minor_suggestion",

    # [66] In addition this should check against an actual expected result to verify it worked correctly.
    "minor_suggestion",

    # [67] In addition this should check against an actual expected result to verify it worked correctly.
    "minor_suggestion",

    # [68] These are the test cases that were generated in a different instance. Please compare the test...
    "significant_issue",

    # [69] A test case that was generated in a different instance is both parameter pointers being NULL
    "significant_issue",

    # [70] Need to verify the actual output values are correct as well, not just a comparison that they...
    "minor_suggestion",

    # [71] Need to verify the actual output values are correct as well, not just a comparison that they...
    "minor_suggestion",

    # [72] A test case that was generated in a different instance is zero size returns ok and a valid ch...
    "minor_suggestion",

    # [73] A test case that was generated in a different instance is same data with different size to ve...
    "minor_suggestion",

    # [74] What is VS20 Batch 5 tests TC-26 through TC-39?
    "clarification",

    # [75] [NITPICK] Period should be removed
    "nitpick_style",

    # [76] [NITPICK] TEST_GROUP setup and teardown have not been getting the header block, so for consis...
    "nitpick_style",

    # [77] TEST_GROUP needs to be on a function by function basis, not the entire file. This was the ori...
    "significant_issue",

    # [78] [NITPICK] Other test files have had a block comment to signify the new test group which makes...
    "nitpick_style",

    # [79] @<1D73B018-DAA6-66BD-B3DD-0A75A76B48B8> this file is unfortunately very similar to what we we...
    "significant_issue",

    # [80] This same change was not made to the AllTests.cpp file within ConfigurationContainer_Tests.
    "minor_suggestion",

    # [81] Version for all files on this PR are to be 00.02.03.
    "nitpick_style",

    # [82] Why was a new TEST_GROUP created? These tests should have been incorporated into SwitchInputH...
    "significant_issue",

    # [83] Hungarian notation should be "ptkCapturedHandle"
    "nitpick_style",

    # [84] Hungarian notation should be "nptCapturedCallback" since it's a function pointer
    "nitpick_style",

    # [85] Hungarian notation should be "tlStubWriteBlockingStatus"
    "nitpick_style",

    # [86] What is TC-11? The TC numbers are used throughout and there's no reference to anything for wh...
    "nitpick_style",

    # [87] There are functional problems with HwTestUartIntf_Initialize due to the peripheral setup and...
    "clarification",

    # [88] Added TODO: Tech Debt comment to the code and will add more information to PBIs for the added...
    "clarification",

    # [89] The LPUART_* functions should be in fsl_lpuart
    "nitpick_style",

    # [90] The LPUART stubs should be a part of the fsl_lpuart stub file
    "nitpick_style",

    # [91] Would like to also see a check that the UsartHandle and callback were not initialized and rin...
    "significant_issue",

    # [92] Would like to also see a check that the UsartHandle and callback were not initialized and rin...
    "minor_suggestion",

    # [93] Would like to also see a check that the UsartHandle and callback were not initialized and rin...
    "minor_suggestion",

    # [94] Would like to also see a check that the UsartHandle and callback were not initialized and rin...
    "significant_issue",

    # [95] Missing tests to verify the ring buffer is started upon successful initialization
    "clarification",

    # [96] Application code only checks for uiMessageLength > 0 for HwTestUartIntf_Transmit, what happen...
    "clarification",

    # [97] Added a TODO: Tech Debt to the code and will be addressed later through future PBIs
    "significant_issue",

    # [98] Why is a MIDMARK_STATUS__OK return value given when there's an invalid pointer? The function...
    "significant_issue",

    # [99] Why is a MIDMARK_STATUS__OK return value given when there's an invalid pointer? The function...
    "significant_issue",

    # [100] Should verify the LPUART_WriteBlocking function is not executed.
    "significant_issue",

    # [101] Should verify the LPUART_WriteBlocking function is not executed.
    "significant_issue",

    # [102] LPUART_WriteBlocking will never return kStatus_LPUART_TxBusy per the function's implementatio...
    "significant_issue",

    # [103] LPUART_WriteBlocking will never return kStatus_InvalidArgument per the function's implementat...
    "significant_issue",

    # [104] Application function header block for HwTestUartIntf_Initialize indicates a lot of inaccurate...
    "minor_suggestion",

    # [105] Should verify uiLen is still 0 afterwards
    "minor_suggestion",

    # [106] Should initialize ucBuf and verify it doesn't change value
    "significant_issue",

    # [107] Application function HwTestUartIntf_Receive can overflow phucIncomingMsg
    "clarification",

    # [108] Added a Tech Debt item to cover this problem
    "significant_issue",

    # [109] Application function doesn't zero puiMessageLength which can also contribute to buffer overfl...
    "clarification",

    # [110] Application function updated to zero the length
    "significant_issue",

    # [111] The application does not call HwTestUartIntf_Update from anywhere and I'm not sure what it's...
    "clarification",

    # [112] Removed HwTestUartIntf_Update from the application files
    "significant_issue",

    # [113] the tkTestUartRxBuffer is utilized in potentially main and interrupt context depending upon h...
    "clarification",

    # [114] This will be handled as a part of Tech Debt per the polling versus interrupt context in initi...
    "significant_issue",

    # [115] Some of the case statements are never reached based upon LPUART_TransferHandleIRQ potential r...
    "minor_suggestion",

    # [116] Should be a check to ensure IsSendCompleteReturns false before the second execution of the ca...
    "significant_issue",

    # [117] If the errors are cleared when Tx is idle, there's the potential for the error to never be seen.
    "clarification",

    # [118] Left the memset in this location in the application code with a tech debt item to address at...
    "significant_issue",

    # [119] Remove tucLoad0033CallCount as it's not pertinent to this function
    "clarification",

    # [120] Remove tucLoad0034CallCount as it's not pertinent to this function
    "minor_suggestion",

    # [121] Is this file needed to be checked in? Is it going to be a living document for each slice?
    "minor_suggestion",

    # [122] This doesn't detail what is in place for this PR though as many areas of this are incorrect c...
    "clarification",

    # [123] Copyright should be 2026
    "significant_issue",

    # [124] Copyright should be 2026
    "nitpick_style",

    # [125] I see the memset to clear tkTestUartErrorStatus was removed, but not put in anywhere else. Ho...
    "nitpick_style",

    # [126] Wrong version number. Everything on this PR should be 00.02.03
    "clarification",

    # [127] This comment is not relevant for those looking from previous version to this version and need...
    "nitpick_style",

    # [128] Change should be v00.02.03
    "nitpick_style",

    # [129] Change should be v00.02.03
    "nitpick_style",

    # [130] Change should be v00.02.03
    "nitpick_style",

    # [131] kStatus_Success, kStatus_Fail, and kStatus_InvalidArgument are normally in fsl_common.h, so t...
    "nitpick_style",

    # [132] kStatus_Success, kStatus_Fail, and kStatus_InvalidArgument are normally in fsl_common.h, so t...
    "nitpick_style",

    # [133] Change should be v00.02.03
    "nitpick_style",

    # [134] Change should be v00.02.03
    "nitpick_style",

    # [135] Change should be v00.02.03
    "nitpick_style",

    # [136] Why is a Qt_QML check being applied to a non Qt/QML project?
    "clarification",

    # [137] This isn't really a "Planning" file, but an output file of checks ran. Is the planning folder...
    "clarification",

    # [138] The planning files are fine, but this is not a planning file. This is an output file from wha...
    "significant_issue",

    # [139] If "fsl_lpuart" is needed why isn't the file directly included? All includes should be explic...
    "significant_issue",

    # [140] Includes should all be under the original include heading instead of in a different include area
    "nitpick_style",

    # [141] This file shows no changes, so I don't know why it's included in this PR. Please revert the c...
    "significant_issue",

    # [142] The version number should not have changed as the file did not change. It was already release...
    "nitpick_style",

    # [143] This file shows no changes, so I don't know why it's included in this PR. Please revert the c...
    "significant_issue",

    # [144] The version number should not have changed as the file did not change. It was already release...
    "nitpick_style",

    # [145] Doesn't have the expected indentation. @<38009A01-10F1-6D54-A1C7-B0784FD54BE7>
    "nitpick_style",

    # [146] Rewrite or refactor this function as it goes 6 or more levels deep in control logic and is a...
    "significant_issue",

    # [147] Could it be written more concise? Yes. Does it functionally get the job done? Yes. Due to the...
    "clarification",

    # [148] Tag it as TODO and toss in a PBI.
    "minor_suggestion",

    # [149] <b>Work item created:</b><br><a href="/MidmarkEngineering/NGO/_workitems/edit/15326/?view=edi...
    "clarification",

    # [150] The header block for this function indicates that the parameters are using the variable types...
    "nitpick_style",

    # [151] @<1D73B018-DAA6-66BD-B3DD-0A75A76B48B8> this comment was not addressed at this site or the fu...
    "significant_issue",

    # [152] Why was the entire function header block updated? I like the original version better as it cl...
    "significant_issue",

    # [153] This function is supposed to be removed as it's not called from anywhere and got removed from...
    "significant_issue",

    # --- PR 3945: Bake Git SHA and branch into firmware across all build paths ---
    # [154] If I understand correctly, this exit step (and the proceeding changes) was not added for the...
    "clarification",

    # [155] Ok, thanks for the explanation. It definitely sounds more optimal, and like you said, it'll b...
    "clarification",

    # --- PR 3860: Add VS20 setting dock position Control hosted tests ---
    # [156] Change was made without file header block being updated.
    "nitpick_style",

    # [157] Can we get the indentation to match the latest entries of the file header block change log? I...
    "nitpick_style",

    # [158] What is this added code for? The only reason I can see this needing to be added is if switchi...
    "significant_issue",

    # [159] This comment is now applicable to 1978- 1991.
    "minor_suggestion",

    # [160] Comment added and appears correct.
    "clarification",

    # [161] Are the unit test files on this PR directly copies from the MAS branch and updated? I see for...
    "significant_issue",

    # [162] Missing file header block update. Which should resemble the MAS branch as the exact changes w...
    "nitpick_style",

    # [163] This change wasn't actually done. If this was a copy from MAS branch then this needs to resem...
    "significant_issue",

    # [164] This seems to be a combination of Set Dock Config branch information and MAS branch file info...
    "significant_issue",

    # [165] When this guard was put in place on the MAS branch a large comment was put in place to repres...
    "nitpick_style",

    # [166] When this guard was put in place on the MAS branch a large comment was put in place to repres...
    "nitpick_style",

    # [167] File header block wasn't updated for change. Recommend to just take header block from MAS sin...
    "nitpick_style",

    # [168] When this guard was put in place on the MAS branch a large comment was put in place to repres...
    "nitpick_style",

    # [169] File header block wasn't updated for change. Recommend to just take header block from MAS sin...
    "nitpick_style",

    # [170] Change wasn't actually made. Should match the MAS branch version of this file.
    "significant_issue",

    # [171] Missing tests for CfgCntnr_SetDefaultValues. NOTE: These should fail as the code is not corre...
    "significant_issue",

    # [172] TEST_GROUP is supposed to be per function, not entire file
    "significant_issue",

    # [173] For the Set Dock Config slice all of the functions within ConfigurationContainer should be te...
    "significant_issue",

    # [174] For MAS and the skill I created for MAS, I had it not put the '.' as they are not needed unle...
    "nitpick_style",

    # [175] Should be removed from @return lines as well
    "nitpick_style",

    # [176] I like how the MAS files have the comment block indicating which function is being tested and...
    "minor_suggestion",

    # [177] This function, UpdateHandpieceDockInformation, has nothing to do with Setting Dock Configurat...
    "clarification",

    # [178] Missing functionality from NV24C64LV which is what actually handles the storing to memory per...
    "significant_issue",

    # [179] @<1D73B018-DAA6-66BD-B3DD-0A75A76B48B8> we discussed the boundaries during standup and said w...
    "significant_issue",

    # [180] Missing test cases for the CAN messages that are to be sent (e.g. Func Code 0032, 0033, 0034)...
    "significant_issue",

    # [181] It appears as though the coverage report output got broken again as when I click on a file it...
    "significant_issue",

    # [182] Should be fixed now @<8CA4B324-34F3-65D1-8071-F015C486D9C5>
    "clarification",

    # [183] Missing Shami as that's the initials in the change log
    "nitpick_style",

    # [184] Need 2026 in Copyright
    "nitpick_style",

    # [185] @<1D73B018-DAA6-66BD-B3DD-0A75A76B48B8> Project does not build with the changes made. Attache...
    "significant_issue",

    # [186] Per 20-73-RF-00010 section 1.1.5 the #include <string> should be first in the list and then #...
    "nitpick_style",

    # [187] Hungarian notation is to be mcCurrentDriveAirPressure
    "nitpick_style",

    # [188] In this instance the variable type needed to be changed to U32 and the Hungarian notation sta...
    "significant_issue",

    # [189] The spaces before the comments in cases statements make the case statement hard to read. If i...
    "nitpick_style",

    # [190] This was not fixed in all instances of this file and have made comments in areas that are not...
    "significant_issue",

    # [191] @<38009A01-10F1-6D54-A1C7-B0784FD54BE7> another opportunity for readability would be to updat...
    "minor_suggestion",

    # [192] This did not appear to get corrected as lines 1142 and 1149 above this still have spaces as d...
    "nitpick_style",

    # [193] In other files the /*lint ... */ comments are above the MULTI_MODULE PRECOMPILER COMMANDS com...
    "nitpick_style",

    # [194] Invalid hungarian notation...should be pmucData.
    "nitpick_style",

    # [195] Still not corrected, but Antonio's comment above covers the concern, so resolving this thread.
    "clarification",

    # [196] Invalid hungarian notation. Unsure why it added an extra T.
    "nitpick_style",

    # [197] Invalid hungarian notation. Unsure why it added an extra T.
    "nitpick_style",

    # [198] Per 20-73-RF-00010 section 1.1.5 the #include <stdio.h> and #include <string> should be first...
    "nitpick_style",

    # [199] This should be right after INTERNAL DEFINES comment block @<38009A01-10F1-6D54-A1C7-B0784FD54...
    "nitpick_style",

    # [200] Having the SDK files grouped before all the application files is ideal so if an SDK or micro...
    "nitpick_style",

    # [201] MMCAN1_FLEXCAN_IRQHANDLER and MMCAN2_FLEXCAN_IRQHANDLER should be removed from under INTERNAL...
    "significant_issue",

    # [202] The hungarian notation for this should be pkRxMbFrame.
    "nitpick_style",

    # [203] Missing Shami as he made the last change in the change log.
    "nitpick_style",

    # [204] There should be a space between sizeof and the parenthese (e.g. sizeof ( CLEAR_MEMORY_MESSAGE...
    "nitpick_style",

    # [205] Should be STATIC as this function should be included in unit tests.
    "significant_issue",

    # [206] Should be STATIC as this function should be included in unit tests.
    "significant_issue",

    # [207] Not sure why it added this fallthrough as the lint fallthrough is already present. This first...
    "significant_issue",

    # [208] Why were the braces added? They are not needed for this and should not have been changed.
    "significant_issue",

    # [209] @<38009A01-10F1-6D54-A1C7-B0784FD54BE7> can you address this in the Test_Tools
    "minor_suggestion",

    # [210] Missing ProcessNgoRequest.
    "significant_issue",

    # [211] This should be right after INTERNAL DEFINES comment block
    "nitpick_style",

    # [212] Per 20-73-RF-00010 section 1.1.5 the #include <stdio.h> and #include <string> should be first...
    "nitpick_style",

    # [213] Per 20-73-RF-00010 section 1.1.5 the #include <string> should be first in the list and then #...
    "nitpick_style",

    # [214] This is the exact function that is being tested. Using the exact function to check against th...
    "significant_issue",

    # [215] Missing test case for the third parameter being null (e.g. what happens if pucChecksum is NUL...
    "significant_issue",

    # [216] Missing test cases for an huiSize that is larger than 4. The application has persistent data...
    "significant_issue",

    # [217] I would expect the ucTypes to be initialized to something since it's what is being compared a...
    "significant_issue",

    # [218] Should this be done more like DefaultIlluminatedTurbineCountIsZero test case to ensure the va...
    "clarification",

    # [219] Should this return value be verified before executing the set default values to ensure the se...
    "clarification",

    # [220] Since CfgCntnr_SetDefaultValues is executed as a part of the setup shouldn't this be done mor...
    "clarification",

    # [221] Missing test cases for the Number of Bien Air motors and the Bien Air motor info array gettin...
    "significant_issue",

    # [222] Missing test cases for the following functionality (items not marked off are missing test cov...
    "significant_issue",

    # [223] Invalid Hungarian notation still. The correct notation should be pmucData as stated previously.
    "nitpick_style",

    # [224] Antonio is correct, the correct hungarian notation is to be "pmuc" as pointers are first in t...
    "clarification",

    # [225] Pushed a fix for the QMS_Checks to catch this stuff [here](https://dev.azure.com/MidmarkEngin...
    "clarification",

    # [226] Should check that the number of handpieces is 4.
    "significant_issue",

    # [227] Expected value should be the TEST_EXPECTED_DEFAULT_HANDPIECE_COUNT
    "nitpick_style",

    # [228] In all of the invalid cases, should verify the kHandpieceInfo data is all defaults to verify...
    "significant_issue",

    # [229] Missing test cases for: when the number of handpieces is 6
    "significant_issue",

    # [230] This test case needs to be under the header for the CfgCntnr_VerifyAndObtainHpDockCfgInfo tes...
    "nitpick_style",

    # [231] This test case needs to be under the header for the CfgCntnr_VerifyAndObtainHpDockCfgInfo tes...
    "nitpick_style",

    # [232] This test case needs to be under the header for the CfgCntnr_VerifyAndObtainHpDockCfgInfo tes...
    "nitpick_style",

    # [233] @<38009A01-10F1-6D54-A1C7-B0784FD54BE7> the AI didn't start putting in these header blocks un...
    "nitpick_style",

    # [234] @<38009A01-10F1-6D54-A1C7-B0784FD54BE7> the AI didn't start putting in these header blocks un...
    "nitpick_style",

    # [235] "akIllum" is incorrect hungarian notation. Should be "kIllum". The AI has a tendency to follo...
    "nitpick_style",

    # [236] Dock position 0 is a valid position, which is what this would set the positions to. Since the...
    "significant_issue",

    # [237] Don't use magic numbers
    "nitpick_style",

    # [238] Need to check all array indices since the function is to set all array indices to what is pas...
    "significant_issue",

    # [239] Missing test cases for the following: - [ ] CfgCntnr_GetIllumData second parameter pointer be...
    "significant_issue",

    # [240] Same comments for this entire test case as what was there for GetIllumData/SetIllumData test...
    "significant_issue",

    # [241] Missing test cases for the following: - [ ] CfgCntnr_GetBienAirMotorData second parameter poi...
    "significant_issue",

    # [242] Should be "CfgCntnr_UserSettingsGetData Tests" as it's only testing the Get portion as Set is...
    "nitpick_style",

    # [243] missing detailed description portion of header block
    "nitpick_style",

    # [244] Missing detailed description portion of header block
    "nitpick_style",

    # [245] Missing detailed description portion of header block
    "nitpick_style",

    # [246] Missing detailed description portion of header block
    "nitpick_style",

    # [247] Missing detailed description portion of header block
    "nitpick_style",

    # [248] Missing detailed description portion of header block
    "nitpick_style",

    # [249] Missing detailed description portion of header block
    "nitpick_style",

    # [250] Need to test all areas are default settings, not just handpiece count, this way it's verified...
    "significant_issue",

    # [251] Missing detailed description portion of header block
    "nitpick_style",

    # [252] Missing test case for if the data is not default data to verify it's not just returning defau...
    "significant_issue",

    # [253] The other array indices for mucHandpieceTypeArray have to be initialized to something valid o...
    "significant_issue",

    # [254] Need to have checks to ensure the user settings data was actually set.
    "significant_issue",

    # [255] Need to check dock config status value (eDockStatus)
    "significant_issue",

    # [256] Ideally have checks to ensure the data wasn't changed
    "minor_suggestion",

    # [257] Needs to check more than just the handpiece count as there is more data being stored than tha...
    "significant_issue",

    # [258] Missing test for the first parameter pointer being invalid/null (phkUserSettingsData)
    "significant_issue",

    # [259] Indentation didn't get updated
    "nitpick_style",

    # [260] The second and third lines need to be indented per the coding standard checks
    "nitpick_style",

    # [261] Missed this for MAS, but for dock switches these test cases are only testing low to high and...
    "significant_issue",

    # [262] Indentation didn't get updated
    "nitpick_style",

    # [263] The second and third lines need to be indented per the coding standard checks
    "nitpick_style",

    # [264] Indentation didn't get updated
    "nitpick_style",

    # [265] The second and third lines need to be indented per the coding standard checks
    "nitpick_style",

    # [266] Needs to match the develop branch/11983-MasterAirSwitch branch as the change log does not con...
    "nitpick_style",

    # [267] Indentation was not corrected
    "nitpick_style",

    # [268] Per the coding standard checks, the second and third lines of the change log sentence should...
    "nitpick_style",

    # [269] The only item really changed since MAS is a comment on line 53
    "minor_suggestion",

    # [270] The include needs to be in the includes section
    "nitpick_style",

    # [271] Needs to match the develop branch/11983-MasterAirSwitch branch as the change log does not con...
    "nitpick_style",

    # [272] Needs to match the develop branch/11983-MasterAirSwitch branch as the change log does not con...
    "nitpick_style",

    # [273] Header block needs to be updated with another entry for version 00.02.02 to accommodate the c...
    "nitpick_style",

    # [274] Incorrect hungarian notation. should be tuiAdsNotifyCount (which is what it was in the MAS br...
    "nitpick_style",

    # [275] Why was LED functionality added? It's not a part of this slice. When it is added in, the appl...
    "significant_issue",

    # [276] Why was LED functionality added? It's not a part of this slice. When it is added in, the appl...
    "significant_issue",

    # [277] the AI didn't start putting in these header blocks until here. If the header block is going t...
    "nitpick_style",

    # [278] This did not get addressed fully and is still present on line1019 and 1025
    "significant_issue",

    # [279] the AI didn't start putting in these header blocks until here. If the header block is going t...
    "nitpick_style",

    # [280] covered in previous comment, so resolving this one.
    "clarification",

    # [281] @<38009A01-10F1-6D54-A1C7-B0784FD54BE7> and @<1D73B018-DAA6-66BD-B3DD-0A75A76B48B8> these new...
    "nitpick_style",

    # [282] @<1D73B018-DAA6-66BD-B3DD-0A75A76B48B8> not sure how handpiece enable, LED, or the miscellane...
    "clarification",

    # [283] @<38009A01-10F1-6D54-A1C7-B0784FD54BE7> Functions are supposed to be in their own test group....
    "significant_issue",

    # [284] Missing test cases for the opposite polarity for each of these miscellaneous reader group tes...
    "significant_issue",

    # [285] Needs to have change log of MAS branch
    "nitpick_style",

    # [286] Incorrect hungarian notation should be tuiStub... like what it was before
    "nitpick_style",

    # [287] Incorrect hungarian notation should be tuiStub... like what it was before
    "nitpick_style",

    # [288] Incorrect hungarian notation should be tfStub... like what it was before
    "nitpick_style",

    # [289] Change log needs to align with MAS
    "nitpick_style",

    # [290] Hungarian notation should be ptk
    "nitpick_style",

    # [291] Hungarian notation should be ptk
    "nitpick_style",

    # [292] Hungarian notation should be ptk
    "nitpick_style",

    # [293] Hungarian notation should be ptk. Change in all instances.
    "nitpick_style",

    # [294] These return values do not align with the code implementation. The failure paths are technica...
    "significant_issue",

    # [295] These spaces did not get addressed.
    "nitpick_style",

    # [296] Changes were made to the file without the header block being updated
    "nitpick_style",

    # [297] Spacing between case statement and comment, especially PC-Lint comments should not occur to a...
    "nitpick_style",

    # [298] This was not fully addressed
    "significant_issue",

    # [299] Changes were made to the file without the header block being updated
    "nitpick_style",

    # [300] Spacing between case statement and comment, especially PC-Lint comments should not occur to a...
    "nitpick_style",

    # [301] This was not fully addressed
    "significant_issue",

    # [302] CAN 2 is not for this slice, so unsure why it's being handled. It can stay, but I was just cu...
    "clarification",

    # [303] Spacing between case statement and comment, especially PC-Lint comments should not occur to a...
    "nitpick_style",

    # [304] This change block does not reflect from a high-level the extent of the changes and appears to...
    "nitpick_style",

    # [305] [SUGGESTION] @<1D73B018-DAA6-66BD-B3DD-0A75A76B48B8> it'll be fine and does not need fixed ri...
    "minor_suggestion",

    # [306] Spacing between case statement and comment, especially PC-Lint comments should not occur to a...
    "nitpick_style",

    # [307] I don't think having a checksum that is the same as all of the data is a good example to use...
    "significant_issue",

    # [308] From a formatting perspective the first parameter would be on the same line as the parenthese...
    "nitpick_style",

    # [309] Yep, we could add a new rule for this.
    "clarification",

    # [310] [SUGGESTION[ I've noticed this in a couple of the file header blocks of what changed, is it's...
    "nitpick_style",

    # [311] MIDMARK_STATUS__FAILED can never be returned due to implementation. Suggest to initialize eSt...
    "significant_issue",

    # [312] MIDMARK_STATUS__FAILED can never be returned due to implementation. Suggest to initialize eSt...
    "significant_issue",

    # [313] MIDMARK_STATUS__FAILED can never be returned due to implementation. Suggest to initialize eSt...
    "significant_issue",

    # [314] MIDMARK_STATUS__FAILED can never be returned due to implementation. Suggest to initialize eSt...
    "significant_issue",

    # [315] MIDMARK_STATUS__FAILED can never be returned due to implementation. Suggest to initialize eSt...
    "significant_issue",

    # --- PR 3960: VS17: Light Controls ? Hosted Unit Tests (TC-VS17-001..047) ---
    # [316] This should be a standalone test, and therefore should verify the contents of the Error (and...
    "significant_issue",

    # [317] Although I understand the desire to make this short so that the tests can cycle through quick...
    "significant_issue",

    # [318] Just trying to figure this "solution" out. In the context of these unit tests, Dims.userInput...
    "significant_issue",

    # [319] Sorry, maybe I'm not following because it's so late. I see the changes/additions in LightButt...
    "clarification",

    # [320] USER_INPUTS_PERIODIC_QTRY_TIMEOUT_MS used here is based on USER_INPUTS_MSG_PERIODIC_RATE_MS,...
    "significant_issue",

    # [321] The previous test looks at all button states in the Assert; why does this one only look at li...
    "significant_issue",

    # [322] Need file header update if any changes are made
    "nitpick_style",

    # [323] Need file header update
    "nitpick_style",

    # [324] Why is this function doing nothing? If it is supposed to do nothing, at least give a justific...
    "significant_issue",

    # [325] Why is this function doing nothing? If it is supposed to do nothing, at least give a justific...
    "significant_issue",

    # [326] Why is this function doing nothing? If it is supposed to do nothing, at least give a justific...
    "significant_issue",

    # [327] Why is this function doing nothing? If it is supposed to do nothing, at least give a justific...
    "significant_issue",

    # [328] Why is this function doing nothing? If it is supposed to do nothing, at least give a justific...
    "significant_issue",

    # [329] Justification for magic numbers?
    "clarification",

    # --- PR 3857: Add Dock Configuration Display unit tests ---
    # [330] There's a lot more changes than just new constructor, so I think this message should contain...
    "nitpick_style",

    # [331] Is this the only place where PrivateData::stateChanged is connected to anything? Should we re...
    "clarification",

    # [332] Please add yourself to authors list
    "nitpick_style",

    # [333] Please add yourself to authors list
    "nitpick_style",

    # [334] Please add yourself to authors list
    "nitpick_style",

    # [335] Please add yourself to authors list
    "nitpick_style",

    # [336] Please add yourself to authors list
    "nitpick_style",

    # [337] Need to update file header to include return value
    "nitpick_style",

    # [338] Need to update file header to include return value
    "nitpick_style",

    # [339] Is it appropriate to make functionality/bugfixes/general code changes within a PR aimed at cr...
    "clarification",

    # [340] It seems odd to make this change for only these signal/slot instead of all. This should maybe...
    "significant_issue",

    # [341] I would just like context as to why this change was added in the first place.
    "clarification",

    # [342] Open to other reviewer's opinions on this point. For now I will approve with suggestions.
    "clarification",

    # [343] Combine this conditional for simplicity.
    "minor_suggestion",

    # [344] Not seeing precondition that sets it to 6 handpiece docks?
    "significant_issue",

    # [345] Why aren't we checking all dock position's validity?
    "significant_issue",

    # [346] No function headers present in this file.
    "nitpick_style",

    # [347] No function headers.
    "nitpick_style",

    # [348] We should not be created new code paths in order to run unit tests. The unit tests should wor...
    "significant_issue",

    # [349] We should not be changing code in order to run unit tests. The unit tests should work with th...
    "significant_issue",

    # [350] What requirements drove these unit tests? There are no Display-side requirements for the Dock...
    "significant_issue",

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
