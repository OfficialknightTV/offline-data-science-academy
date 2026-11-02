#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

/// Called only from the controller's serial runtime queue.
@interface AcademyPythonEngine : NSObject
- (BOOL)prepareWithResourceRoot:(NSString *)resourceRoot
                      dataRoot:(NSString *)dataRoot
                         error:(NSError **)error
    NS_SWIFT_NAME(prepare(resourceRoot:dataRoot:));
- (nullable NSString *)dispatchJSON:(NSString *)request
                              error:(NSError **)error
    NS_SWIFT_NAME(dispatch(json:));
@end

NS_ASSUME_NONNULL_END
