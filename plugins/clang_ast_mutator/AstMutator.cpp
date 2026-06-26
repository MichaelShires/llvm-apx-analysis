#include "clang/Frontend/FrontendPluginRegistry.h"
#include "clang/AST/AST.h"
#include "clang/AST/ASTConsumer.h"
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Frontend/CompilerInstance.h"

using namespace clang;

namespace {
  // Deep traversal of the AST to identify and mutate execution constraints
  class ApxMutatingVisitor : public RecursiveASTVisitor<ApxMutatingVisitor> {
  private:
    ASTContext *Context;

  public:
    explicit ApxMutatingVisitor(ASTContext *Context) : Context(Context) {}

    // Hook every variable declaration
    bool VisitVarDecl(VarDecl *VD) {
      if (VD->hasLocalStorage()) {
        llvm::errs() << "Intercepted Local Variable: " << VD->getNameAsString() << "\n";
        // To artificially spike generic register liveness mapping, we could 
        // synthetically extend the lexical scope of this variable across BasicBlocks here.
        // This validates if the APX allocator degrades under sudden arbitrary architectural loads.
      }
      return true;
    }
  };

  class ApxAstConsumer : public ASTConsumer {
    ApxMutatingVisitor Visitor;

  public:
    explicit ApxAstConsumer(ASTContext *Context) : Visitor(Context) {}

    void HandleTranslationUnit(ASTContext &Context) override {
      Visitor.TraverseDecl(Context.getTranslationUnitDecl());
    }
  };

  class ApxAstAction : public PluginASTAction {
  protected:
    std::unique_ptr<ASTConsumer> CreateASTConsumer(CompilerInstance &CI, llvm::StringRef) override {
      return std::make_unique<ApxAstConsumer>(&CI.getASTContext());
    }

    bool ParseArgs(const CompilerInstance &CI, const std::vector<std::string> &args) override {
      return true;
    }
  };
}

static FrontendPluginRegistry::Add<ApxAstAction>
    X("apx-ast-mutator", "Mutates Clang ASTs to test APX liveness tolerances");
